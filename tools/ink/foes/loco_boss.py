"""The Night Express: two engines coupled back to back on one fire, as the double engines of the mountain lines were. The red bull and its midnight
blue brother rise from the same firebox, and when that goes out one falls asleep on the other.
"""

from __future__ import annotations

import math

import numpy as np

from kit import TAU, Foe, aim, curve, frames, move, scale, stuff, turn, v
from loco import UPRIGHT, buffer, burst, cylinder, driver, face, rod_between, shown, steam, ways
from steam import facing

VIEW = dict(yaw=20, raised=8, room=(8, 30, 8))
SHEET = facing(VIEW["yaw"], VIEW["raised"])
EDGE = (-3.95, 4.0, 7.9)
WHEEL, AXLE = 0.95, 1.6  # of the driving wheels: how large, and how far from the middle
SIZE = 1.04  # of the heads

# Angles in degrees. What there is two of stands as (red, blue): the red engine is the one on the left.
REST = dict(
    roll=0.0,  # how far it has rolled toward the hero
    sink=0.0,
    lean=0.0,  # the body tipped toward the hero
    # Each head: where its neck joins it (x, y, z), turned toward the viewer, nodding, and hanging to a side
    red=(-1.6, 0.15, 4.15, 36.0, 6.0, 4.0),
    blue=(1.75, 0.35, 4.8, 48.0, 8.0, -5.0),
    jaws=(58.0, 26.0),
    lids=(0.12, 0.46),  # 1 is shut
    gaze=((0.0, 0.0), (0.0, 0.0)),  # of the pupils: up, and toward the viewer's right
    lamps=(1.0, 1.0),  # below a half they are out
    stacks=(0.0, 0.0),
    # Each arm: the way down from level, what the forearm is bent, how far its piston is out, and the whole arm swung toward the viewer
    left=(52.0, -104.0, 0.0, 26.0),
    right=(58.0, -112.0, 0.0, 30.0),
    wheel=20.0,
    fire=1.0,
    flame=0.0,  # 0..1, once around
    puffs=(),  # from the red chimney; see `steam` in loco.py
    puffs2=(),  # from the blue one, and all else
    coals=0.0,  # seconds since the fire fell out of its door
    cold=0.0,  # 1: those coals are out
)


def floor(x, y):
    """The floor is seen a little from above, so what comes closer than the wheels has to be held higher to stand on it."""
    a = math.radians(VIEW["yaw"])
    return max(-1.0 - x * math.sin(a) - y * math.cos(a), 0.0) * math.tan(math.radians(VIEW["raised"]))


def dyed(f, start, **mats):
    """What has been built since `start` in other stuffs."""
    for rows in f.rows[start:]:
        for a, b in mats.items():
            if a in f.mats and rows[0, 1] == f.mats[a]:
                rows[:, 1] = f.mats.setdefault(b, len(f.mats))
                break


BLUE = dict(lake="night", brass="silver", gilt="silver", copper="steel")


def head(f, p, k):
    """The face of the engine, with pupils and lids to its lamps."""
    start = len(f.rows)
    with f.frame(scale(SIZE)):
        face(f, dict(fire=min(p["fire"], 1.25), flame=(p["flame"] + 0.37 * k) % 1.0, jaw=p["jaws"][k], lamp=p["lamps"][k], stack=p["stacks"][k]))
        door, lit = 1.04 * 0.88, p["lamps"][k] >= 0.5
        up = lambda x, y: 0.34 * (1 - min((x * x + y * y) / (door * door), 1.0) ** 1.3)
        gx, gy = p["gaze"][k]
        for s in (-1, 1):
            x, y = 0.33, s * 0.42
            with f.frame(move(x, y, up(x, y) - 0.06), turn("x", -s * 14)):
                with f.frame(move(gx * 0.1, gy * 0.1, 0.155), shown(lit)):
                    f.plate("hole", [(0.1 * math.cos(q), 0.1 * math.sin(q)) for q in np.arange(16) / 16 * TAU], 0.03)
                    f.plate("glint", [(0.04 + 0.032 * math.cos(q), 0.035 + 0.032 * math.sin(q)) for q in np.arange(10) / 10 * TAU], 0.03, 0.02)
                # The lid comes down from the brow
                r, g = 0.25, min(max(p["lids"][k], 0.02), 0.99)
                edge = math.acos(1 - 2 * g)
                f.plate("lid", [(r * math.cos(q), r * math.sin(q)) for q in np.linspace(-edge, edge, 17)], 0.05, 0.2)
    if k:
        dyed(f, start, **BLUE, lid="nightlid", black="nightiron")


def neck(f, way, k):
    """A boiler, with its bands and a dome on its back."""
    start = len(f.rows)
    r = [0.62, 0.7, 0.76, 0.8, 0.83, 0.84]
    f.tube("lake", way, r, 34)
    fr = frames(way)
    for t in (0.16, 0.36, 0.56, 0.76):
        q = np.interp(t, np.linspace(0, 1, 6), r)
        with f.frame(fr[int(t * 59)]):
            f.lathe("gilt", [(q, -0.055), (q + 0.045, -0.055), (q + 0.045, 0.055), (q, 0.055)], 34)
    if k:
        dyed(f, start, **BLUE)


def arm(f, p, k):
    """A cylinder, its piston, and the buffer at the end of it. The right one is the mirror of the left one."""
    up, fore, out, swing = p["right" if k else "left"]
    s = 1 if k else -1
    way = lambda deg: v(s * math.cos(math.radians(deg)), 0, -math.sin(math.radians(deg)))
    start = len(f.rows)
    with f.frame(move(s * 2.3, -0.85, 1.72), turn("z", -s * swing), scale(0.86)):
        with f.frame(turn("x", 90)):
            f.lathe("brass", [(0, -0.2), (0.26, -0.2), (0.3, -0.12), (0.3, 0.12), (0.26, 0.2), (0, 0.2)], 20)
        with f.frame(aim((0, 0, 0), way(up), (0, 1, 0))):
            cylinder(f)
            f.rod("steel", (0, 0, 0.98), (0, 0, 1.25 + out), 0.15)
        elbow = way(up) * (1.25 + out)
        with f.frame(move(*elbow), turn("x", 90)):
            f.lathe("brass", [(0, -0.24), (0.24, -0.24), (0.28, -0.15), (0.28, 0.15), (0.24, 0.24), (0, 0.24)], 18)
        with f.frame(aim(elbow, way(up + fore), (0, 1, 0))):
            buffer(f)
    if k:
        dyed(f, start, **BLUE)


def firebox(f, p):
    """The one fire that both live on, behind an arched door."""
    with f.frame(move(0, 0, 0.9), UPRIGHT):
        top = lambda w, h, r, n=17: [(-w, 0.0), (w, 0.0), *((w * math.cos(q), h + r * math.sin(q)) for q in np.linspace(0, math.pi, n))]
        f.plate("iron", top(1.42, 1.25, 0.85), 1.7)
        f.plate("gilt", top(1.47, 1.25, 0.9), 0.1, 0.86)
        f.plate("iron", top(1.36, 1.25, 0.79), 0.1, 0.88)
        f.rivets("brass", [(1.2 * math.cos(q), 1.25 + 0.68 * math.sin(q), 0.95) for q in np.linspace(0.25, math.pi - 0.25, 9)], 0.055)
        # The mouth of the fire
        f.plate("gilt", [(x, y + 0.14) for x, y in top(0.84, 0.66, 0.76)], 0.12, 0.93)
        f.plate("hole", [(x, y + 0.22) for x, y in top(0.7, 0.6, 0.64)], 0.1, 0.96)
        with f.frame(move(0, 0.24, 1.02), scale(1.0, max(min(p["fire"], 1.0), 1e-3), 1.0)):
            f.plate("coal", top(0.66, 0.56, 0.6), 0.03)
        for i in range(7):
            x, a = (i - 3) * 0.19, TAU * p["flame"]
            tall = 1.02 + 0.14 * math.sin(a * (1 + i % 2) + i * 2.4) - 0.13 * abs(i - 3)
            sway = 0.08 * math.sin(a + i * 1.7)
            with f.frame(move(x, 0.24, 1.05 + 0.02 * (i % 2)), scale(max(min(p["fire"], 1.12), 1e-4))):
                f.plate("ember", [(-0.15, 0), (0.15, 0), (0.16, tall * 0.35), (sway + 0.09, tall * 0.7), (sway * 1.6, tall),
                    (sway - 0.08, tall * 0.75), (-0.16, tall * 0.4)], 0.02)
                f.plate("fire", [(-0.09, 0), (0.09, 0), (0.09, tall * 0.28), (sway * 0.7, tall * 0.58), (-0.09, tall * 0.3)], 0.02, 0.02)
        for i in range(5):
            f.plate("steel", [((i - 2) * 0.27 + a, b) for a, b in ((-0.045, 0.2), (0.045, 0.2), (0.045, 0.52), (0, 0.6), (-0.045, 0.52))], 0.05, 1.13)
        f.plate("steel", [(-0.78, 0.16), (0.78, 0.16), (0.78, 0.27), (-0.78, 0.27)], 0.12, 1.12)
        # The badge of the line: a moon over the door
        with f.frame(move(0, 1.84, 0.96)):
            # Without a disc behind it: that looked like an eye
            q = np.linspace(-2.3, 2.3, 17)
            f.plate("gilt", [(0.05 - 0.27 * math.cos(a), 0.27 * math.sin(a)) for a in q] + [(0.17 - 0.2 * math.cos(a),
                0.215 * math.sin(a)) for a in q[::-1] * 0.95], 0.08, 0.04)
    # The steam dome and the whistle stand between the necks
    with f.frame(move(0, -0.42, 2.93)):
        f.lathe("brass", [(0.42, 0), (0.33, 0.1), (0.31, 0.42), (0.23, 0.6), (0.1, 0.68), (0.01, 0.69)], 26, crease=60)
        f.lathe("brass", [(0.05, 0.66), (0.05, 0.82), (0.12, 0.86), (0.12, 1.08), (0.06, 1.12), (0.01, 1.13)], 14)


COALS = 9


def coals(f, p):
    """The fire falls out of its door and goes out on the floor."""
    rng = np.random.default_rng(8)
    for i in range(COALS):
        a, b, c, d = rng.uniform(-1, 1, 4)
        t = p["coals"] - 0.05 * i
        x, y = 0.75 * a, -1.75 - 0.35 * (b + 1)
        low = floor(x - p["roll"], y) + 0.1
        go = min(max(t, 0.0) / 0.32, 1.0)
        at = v(-p["roll"] + 0.35 * a + (x - 0.35 * a) * go, -1.0 + (y + 1.0) * go, 1.15 + (low - 1.15) * go * go)
        r = 0.13 + 0.035 * c
        for mat, on in (("coal", t > 0 and p["cold"] < 0.5), ("iron", t > 0 and p["cold"] >= 0.5)):
            with f.frame(move(*at) if on else move(0, 0, 1), turn("x", 90 * d), shown(on)):
                f.block(mat, (r * 2, r * 1.7, r * 1.5), bevel=r * 0.4)


def express(**change):
    p = {**REST, **change}
    f = Foe()
    ground = move(-p["roll"], 0, 0)
    body = ground @ move(0, 0, -p["sink"]) @ move(0, 0, 0.95) @ turn("y", -p["lean"]) @ move(0, 0, -0.95)
    heads = []
    for k in (0, 1):
        x, y, z, look, nod, tip = p["blue" if k else "red"]
        heads.append(body @ move(x, y, z) @ turn("z", look) @ turn("y", -nod) @ turn("x", tip) @ aim((0, 0, 0), (-1, 0, -0.12)) @ move(0, 0, 0.8))
    with f.frame(ground):
        # The wheels stay on the rail, however the body tips
        for s in (-1, 1):
            for k, x in enumerate((-AXLE, AXLE)):
                start = len(f.rows)
                turned = p["wheel"] + (0 if s < 0 else 90)
                with f.frame(move(x, s * 1.2, WHEEL), turn("x", 90 if s < 0 else -90)), f.spinning("z", -s * turned):
                    driver(f, WHEEL, 9, 0.34)
                small = p["roll"] / 0.36 * 57.3
                with f.frame(move(1.6 * x, s * 1.05, 0.36), turn("x", 90 if s < 0 else -90)), f.spinning("z", -s * small):
                    f.lathe("steel", [(0.31, -0.1), (0.36, -0.1), (0.36, 0.08), (0.31, 0.1)], 28)
                    f.lathe("iron", [(0, -0.07), (0.31, -0.07), (0.31, 0.06), (0.14, 0.09), (0, 0.09)], 24)
                    f.lathe("brass", [(0, 0.09), (0.1, 0.09), (0.08, 0.17), (0, 0.17)], 12)
                if k:
                    dyed(f, start, **BLUE)
            a = math.radians(p["wheel"] + (0 if s < 0 else 90))
            pin = v(math.cos(a), 0, math.sin(a)) * 0.34
            rod_between(f, "steel", v(-AXLE, s * 1.44, WHEEL) + pin, v(AXLE, s * 1.44, WHEEL) + pin, 0.19, 0.18)
    with f.frame(body):
        for s in (-1, 1):
            f.block("black", (4.8, 0.12, 0.42), (0, s * 0.92, 1.2), bevel=0.03)
        for k, x in enumerate((-AXLE, AXLE)):
            # Splashers over the wheels, and the buffer beams at both ends
            start = len(f.rows)
            arch = [(1.14 * math.cos(q), 1.14 * math.sin(q)) for q in np.linspace(0, math.pi, 19)]
            for y in (-1.0, 1.0):
                with f.frame(move(x, y, WHEEL), UPRIGHT):
                    f.plate("lake", arch, 0.12)
                    f.plate("gilt", [(a * 1.04, b * 1.04) for a, b in arch] + [(a * 0.95, b * 0.95) for a, b in arch[::-1]], 0.5 if y < 0 else 0.1,
                        0.06)
            f.block("lake", (0.24, 2.3, 0.44), (math.copysign(2.35, x), 0, 1.55), bevel=0.04)
            f.block("gilt", (0.28, 2.1, 0.06), (math.copysign(2.35, x), 0, 1.7))
            if k:
                dyed(f, start, **BLUE)
        firebox(f, p)
    for k, m in enumerate(heads):
        s = 1 if k else -1
        foot, end = (body @ v(s * 0.86, 0.25, 2.1, 1))[:3], (m @ v(0, 0, -0.7, 1))[:3]
        back = (m @ v(0, 0, -1.35, 1))[:3]
        up = (body @ v(s * 1.25, 0.4, 3.0, 1))[:3]
        neck(f, curve([foot, (up * 2 + (foot + back) / 2) / 3, back * 0.75 + end * 0.25, end], 60), k)
        with f.frame(m):
            head(f, p, k)
    with f.frame(body):
        arm(f, p, 0)
        arm(f, p, 1)
    coals(f, p)
    r = p["roll"]
    top = [(m @ [1.95 * SIZE, 0, -0.42, 1])[:3] for m in heads]
    from_ = dict(
        red=(top[0], 1.0, 1.0, 20), blue=(top[1], 1.3, 0.75, 20),
        mouth=((heads[0] @ [-0.7, 0.3, 0.6, 1])[:3], -0.9, -0.1, 170), mouth2=((heads[1] @ [-0.7, 0.3, 0.6, 1])[:3], -0.8, 0.1, 170),
        valve=((body @ [0.2, -0.5, 3.9, 1])[:3], 1.9, 0.5, 20), door=((body @ [0, -1.3, 1.7, 1])[:3], 0.3, 1.0, 40),
        low=(v(-2.7 - r, -1.3, 0.45), -0.3, 0.1, 170), low2=(v(2.4 - r, -1.2, 0.45), 0.7, 0.2, 8),
            joint=((body @ [-2.5, -1.2, 1.7, 1])[:3], -0.4, 0.5, 160),
    )
    steam(f, SHEET, EDGE, from_, "red", p["puffs"], 2)
    steam(f, SHEET, EDGE, from_, "blue", p["puffs2"], 8)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def chuffs(t, where, size=0.6):
    """Two breaths from a chimney for every turn of the wheels; the two engines breathe by turns."""
    t += 0.25 if where == "blue" else 0.0
    return [(where, a, size) for a in ((t + 0.3) % 1, (t + 0.8) % 1)]


def by(q, *change):
    """A row of numbers, changed by so much."""
    return tuple(a + b for a, b in zip(q, change))


def both(i, **tracks):
    """`ways` for the two heads and arms at once: names that end in 0 or 1 are the red and the blue part of one."""
    p = ways(i, **tracks)
    for name in ("jaws", "lids", "gaze", "lamps", "stacks"):
        if f"{name}0" in p:
            p[name] = (p.pop(f"{name}0"), p.pop(f"{name}1"))
    return p


RED, NIGHT, LEFT, RIGHT = (REST[q] for q in ("red", "blue", "left", "right"))
AHEAD = (0.0, 0.0)


def idle(i):
    """Steam up. The heads rise and sink by turns; the blue one can hardly keep its eyes open."""
    t = i / 24
    s, c, late = math.sin(TAU * t), math.cos(TAU * t), math.sin(TAU * t - 0.9) + math.sin(0.9)
    tired = REST["lids"][1] + 0.17 * (1 - math.cos(TAU * t))
    return dict(
        flame=t, wheel=REST["wheel"] + 360 * t, puffs=chuffs(t, "red"), puffs2=chuffs(t, "blue"), sink=0.015 * (1 - math.cos(2 * TAU * t)),
        red=by(RED, 0.02 * s, 0, 0.07 * s, 0, 1.6 * late, 0.8 * s), blue=by(NIGHT, -0.02 * s, 0, -0.07 * s, 0, 2.6 * (1 - c), -0.8 * s),
        jaws=(58 + 4 * math.sin(2 * TAU * t), 26 - 3 * s), lids=({9: 0.55, 10: 1.0, 11: 0.5}.get(i, 0.12), tired),
        left=by(LEFT, 2.0 * s, -4 * s, 0.05 * (1 - c), 0), right=by(RIGHT, -2.0 * s, 4 * s, 0.05 * (1 - c), 0),
    )


def hit(i):
    """The heads are knocked together. The red one shakes itself, the blue one looks at it askance."""
    p = both(
        i, roll={0: 0, 2: -0.16, 5: 0.05, 7: 0}, sink={0: 0, 2: 0.12, 4: -0.03, 7: 0}, lean={0: 0, 2: -5, 5: 2, 7: 0},
        red={0: RED, 2: by(RED, 0.62, 0.1, 0.12, 8, -22, -16), 3: by(RED, 0.45, 0.05, 0.0, 6, -8, -12), 5: by(RED, 0.02, 0, -0.08, -4, 6, 2), 7: RED},
        blue={0: NIGHT, 2: by(NIGHT, 0.3, 0.05, -0.05, -14, -14, -14), 4: by(NIGHT, 0.12, 0, -0.05, -14, 4, 2), 7: NIGHT},
        left={0: LEFT, 2: by(LEFT, -44, 10, 0.15, 0), 5: by(LEFT, 7, 0, 0, 4), 7: LEFT},
            right={0: RIGHT, 2: by(RIGHT, -26, -16, 0.05, 6), 5: by(RIGHT, 8, 8, 0, 0), 7: RIGHT},
        jaws0={0: 58, 1: 16, 2: 20, 4: 76, 7: 58}, jaws1={0: 26, 1: 8, 2: 40, 5: 20, 7: 26}, lids0={0: 0.12, 1: 0.9, 2: 0.9, 4: 0.3, 7: 0.12},
            lids1={0: 0.46, 1: 0.9, 2: 0.6, 3: 0.25, 5: 0.3, 7: 0.46},
        gaze0={0: AHEAD, 7: AHEAD}, gaze1={0: AHEAD, 2: (-0.2, 0.7), 5: (-0.2, 0.7), 7: AHEAD}, stacks0={0: 0, 2: -10, 4: 5, 7: 0},
            stacks1={0: 0, 2: -10, 4: 6, 7: 0}, wheel={0: 20, 2: 6, 7: 20},
    )
    return dict(p, fire=1 + 0.12 * (i in (1, 2, 3)), flame=i / 7, puffs=chuffs(i / 14, "red"),
                puffs2=chuffs(i / 14, "blue") + burst(i, 0, 5.5, ("valve", 0.6, 0), ("joint", 0.5, 0.3), ("mouth", 0.5, 0.2), ("door", 0.45, 0.4)))


def strike(i):
    """Both draw back on the fire, and it runs at the hero with the buffer first, the red head low and the blue one over it."""
    back = by(RED, 0.5, 0.15, 0.2, 4, -16, -4), by(NIGHT, 0.35, 0.05, 0.05, 4, -18, 4)
    out = by(RED, 0.24, -0.15, -0.86, 0, 10, 6), by(NIGHT, -1.3, -0.1, -0.25, -14, 8, 8)
    p = both(
        i, roll={0: 0, 3: -0.18, 5: -0.22, 7: 0.24, 9: 0.26, 11: 0.08, 12.5: 0, 13: 0}, lean={0: 0, 4: -6, 5: -6, 7: 3, 9: 2, 12: 0, 13: 0},
            sink={0: 0, 4: 0.1, 7: 0.05, 13: 0},
        red={0: RED, 4: back[0], 5: back[0], 7: out[0], 9: by(out[0], -0.05, 0, -0.08, 0, 4, 0), 12: RED, 13: RED},
            blue={0: NIGHT, 4: back[1], 5: back[1], 7: out[1], 9: by(out[1], -0.08, 0, -0.1, 0, 4, 0), 12: NIGHT, 13: NIGHT},
        left={0: LEFT, 4: (74, -128, 0, 10), 5: (74, -128, 0, 10), 7: (6, -2, 0.0, 33), 9: (8, -4, 0.0, 33), 12: LEFT, 13: LEFT},
            right={0: RIGHT, 4: by(RIGHT, 22, -22, 0, 0), 7: by(RIGHT, -34, 20, 0.2, 0), 9: by(RIGHT, -30, 16, 0.1, 0), 12: RIGHT, 13: RIGHT},
        jaws0={0: 58, 4: 22, 7: 88, 9: 82, 12: 58, 13: 58}, jaws1={0: 26, 4: 12, 7: 84, 9: 76, 12: 26, 13: 26},
            lids0={0: 0.12, 4: 0.3, 7: 0.02, 10: 0.05, 13: 0.12}, lids1={0: 0.46, 3: 0.2, 7: 0.08, 10: 0.12, 12: 0.42, 13: 0.46},
        stacks0={0: 0, 5: 5, 7: -9, 9: 3, 12: 0, 13: 0}, stacks1={0: 0, 5: 5, 7: -9, 9: 3, 12: 0, 13: 0},
            wheel={0: 20, 5: -60, 8: 280, 12: 378, 13: 380},
    )
    return dict(p, fire={5: 1.08, 6: 1.12, 7: 1.12, 8: 1.12, 9: 1.08}.get(i, 1.0), flame=i / 13, puffs=chuffs(i / 26, "red"),
                puffs2=chuffs(i / 26, "blue") + burst(i, 6, 6, ("low", 0.6, 0), ("low2", 0.6, 0), ("mouth2", 0.5, 0), ("valve", 0.6, 0),
                    ("joint", 0.45, 0.2)))


def fall(i):
    """The fire falls out of its door. The red engine goes down at once; the blue one sees it, lies down on it, and is asleep as well."""
    down = by(RED, -0.28, -0.75, -1.5, 8, 20, 14)
    rest = by(NIGHT, -1.62, -0.75, -1.24, -2, 13, 24)
    p = both(
        i, roll={0: 0, 2: -0.14, 6: 0, 15: 0}, lean={0: 0, 2: -4, 7: 3, 15: 3}, sink={0: 0, 2: 0.05, 7: 0.42, 8: 0.32, 10: 0.45, 15: 0.45},
        red={0: RED, 2: by(RED, 0.4, 0.1, 0.2, 6, -22, -10), 4: by(RED, 0.0, 0, 0.0, 6, 0, -4), 7: down, 8: by(down, 0, 0, 0.16, 0, -6, 0), 10: down,
            15: down},
        blue={0: NIGHT, 2: by(NIGHT, 0.2, 0, 0.1, -6, -14, -4), 5: by(NIGHT, 0.0, 0, -0.2, 0, 0, 0), 8: by(NIGHT, -0.3, 0, -0.35, -22, 20, 6),
            9: by(NIGHT, -0.34, 0, -0.36, -22, 20, 6), 13: rest, 14: by(rest, 0, 0, 0.05, 0, -2, 0), 15: rest},
        left={0: LEFT, 2: by(LEFT, -30, 10, 0.1, 0), 6: (6, 10, 0, 42), 9: (4, 14, 0, 44), 15: (4, 14, 0, 44)},
            right={0: RIGHT, 2: by(RIGHT, -24, -14, 0.05, 6), 8: (30, -70, 0, 60), 12: (-4, 22, 0, 65), 15: (-4, 22, 0, 65)},
        jaws0={0: 58, 2: 84, 6: 60, 8: 84, 11: 70, 15: 70}, jaws1={0: 26, 2: 60, 6: 30, 9: 14, 13: 34, 15: 30},
            lids0={0: 0.12, 2: 0.02, 5: 0.5, 8: 0.98, 15: 0.98}, lids1={0: 0.46, 2: 0.1, 8: 0.16, 10: 0.3, 13: 0.8, 14: 0.98, 15: 0.98},
        gaze0={0: AHEAD, 15: AHEAD}, gaze1={0: AHEAD, 5: AHEAD, 7: (-0.8, 0.7), 10: (-0.8, 0.7), 13: AHEAD, 15: AHEAD},
            stacks0={0: 0, 6: 4, 8: -24, 10: -18, 15: -20}, stacks1={0: 0, 12: 0, 14: 10, 15: 8},
        wheel={0: 20, 5: 80, 10: 116, 15: 118}, fire={0: 1.0, 2: 1.1, 4: 0.9, 9: 0.25, 11: 1e-4, 15: 1e-4},
    )
    return dict(p, flame=i / 15, coals=max(0.0, (i - 3) * 0.06), cold=float(i >= 12),
                puffs=[(w, min(a + i / 21, 1), s if a + i / 21 < 1 else 0.0) for w, a, s in chuffs(0, "red")],
                puffs2=[(w, min(a + i / 21, 1), s if a + i / 21 < 1 else 0.0) for w, a, s in chuffs(0, "blue")]
                + burst(i, 0, 5, ("valve", 0.8, 0), ("joint", 0.6, 0.6)) + burst(i, 1, 9, ("door", 0.7, 3), ("low", 0.5, 5.4), ("low2", 0.5, 5.4)))


FOES = {
    "loco_boss": dict(
        make=express, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), boss=True, **VIEW,
        stuffs=dict(
            night=stuff((70, 96, 196), (12, 16, 56), 1.0, 0.5),
            nightiron=stuff((84, 94, 150), (16, 18, 46), 1.0, 0.55),
            silver=stuff((214, 226, 240), (40, 50, 74), 1.0, 0.34),
            lid=stuff((196, 78, 62), (70, 14, 14), 1.0, 0.3),
            nightlid=stuff((98, 124, 214), (16, 20, 64), 1.0, 0.3),
            glint=stuff((255, 252, 240), (40, 30, 30), 0.4, 0.0, 0.0, True),
        ),
    ),
}
