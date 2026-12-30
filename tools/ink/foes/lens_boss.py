"""First Order Light: the lighthouse lens grown up, still in its lighthouse. It stands on six screw piles as such lights do in shallow water, under
a red roof with a gull on it, and its beam goes round. The lens itself is the eye that never leaves the hero; the beam comes round and falls on him
like a scythe.
"""

from __future__ import annotations

import math

import numpy as np

from bestiary import turned
from kit import TAU, Foe, aim, move, scale, stuff, turn, unit, v
from lens import SIGHT, bend, cracks, eye, flare, hive, iris
from loco import burst, shown, steam, ways
from steam import facing

# Feet, seen from above: near ones from front to back, then the far ones. None stands before the eye.
PILES = [(-1.0, -2.05), (0.75, -2.3), (2.3, -1.15), (-2.35, 0.85), (-0.6, 2.2), (1.7, 1.9)]
UPPER, LOWER = 1.55, 2.45  # how long the two parts of a leg are
STILL = (0.0,) * 6
DECK = 2.05  # how high the gallery is
VIEW = dict(yaw=30, raised=8, room=(20, 26, 14))
SHEET = facing(VIEW["yaw"], VIEW["raised"])
EDGE = (-3.5, 3.4, 7.2)
REST = dict(
    at=(0.0, 0.0, 0.0), tilt=3.0, look=14.0, lean=0.0,
    spin=0.0,  # the rings of the great lens
    iris=0.8, lamp=1.0, frown=13.0,
    round=0.0, light=1.0,  # the beam: turns, and how far it reaches
    windows=1.0,  # 1 all lit, 0 dark, a half: only two of them
    lift=STILL, slide=STILL, give=STILL,  # as in the lens
    gather=0.0, blast=0.0,  # light drawn in, and all of it thrown at one place
    up=0.0,  # the roof raised from the lantern
    roof=(0.0, 0.0, 3.0, 0.0, 0.0), off=0.0,  # where the roof lies when it has come off: place, and how it leans
    crack=0.0, shards=0.0,
    roost=0.0, gull=(0.0, 0.0, 0.0), wings=0.0, flap=0.0, head=0.0,
     # the gull: on the roof (0) or on the lamp (1), away from there, wings spread, beating; and where it looks
    puffs=(),
)
AIM = v(-3.55, -0.2, 3.7)  # where the beam falls
SHARDS, RAYS = 9, 7


def pile(f, hip, foot, pole):
    """A leg of a screw-pile light: a red strut, a white pile with red bands, and the iron screw that holds it in the ground."""
    knee, foot = bend(hip, foot, UPPER, LOWER, pole)
    knee[2] = max(knee[2], 0.2)
    turned(f, "roof", hip, knee, [(0.13, 0), (0.17, 0.08), (0.11, 0.18), (0.12, 0.8), (0.1, 1)], 14)
    turned(f, "white", knee, foot, [(0.1, 0), (0.15, 0.06), (0.12, 0.14), (0.1, 0.9)], 14)
    for t in (0.22, 0.5):
        turned(f, "roof", knee, foot, [(0.1, t), (0.128, t + 0.005), (0.122, t + 0.13), (0.09, t + 0.135)], 14)
    way = unit(foot - knee)
    turned(f, "steel", knee, foot, [(0.1, 0.8), (0.13, 0.81), (0.11, 0.9), (0.0, 1)], 12)
    with f.frame(aim(foot - way * 0.42, way), turn("y", 14)):
        f.lathe("steel", [(0.05, -0.04), (0.33, -0.03), (0.35, 0.0), (0.33, 0.03), (0.05, 0.04)], 24)
    for at, r in ((knee, 0.21), (hip, 0.19)):
        with f.frame(aim(at, np.cross(unit(foot - hip), pole))):
            f.lathe("brass", [(0, -r * 0.8), (r * 0.9, -r * 0.8), (r, -r * 0.6), (r, r * 0.6), (r * 0.9, r * 0.8), (0, r * 0.8)], 18)
            f.lathe("iron", [(0, -r), (r * 0.4, -r), (r * 0.4, r), (0, r)], 10)


def eyelet(f, wide):
    """One of the small eyes beside the great one."""
    f.lathe("brass", [(0.3, -0.3), (0.42, -0.3), (0.42, 0.06), (0.36, 0.14), (0.3, 0.12), (0.3, -0.3)], 26)
    f.lathe("amber", [(0.31, 0.0), (0.2, 0.05), (0.03, 0.06)], 24, crease=170)
    with f.frame(move(0, 0, 0.07), scale(max(wide, 1e-4), max(wide, 1e-4), 1)):
        f.plate("pupil", [(0.17 * math.cos(q), 0.17 * math.sin(q)) for q in np.arange(18) / 18 * TAU], 0.02)
        f.plate("figure", [(0.08 + 0.05 * math.cos(q), 0.05 + 0.05 * math.sin(q)) for q in np.arange(10) / 10 * TAU], 0.02, 0.015)


def beam(f, long):
    """The light that goes round, along z: a cone that ends in rays."""
    s = max(long, 1e-4)
    with f.frame(scale(s if long > 0.05 else 1e-4)):
        f.lathe("glow", [(0.03, 0.0), (0.2, 0.0), (0.4, 1.55), (0.03, 1.5)], 22)
        for i in range(RAYS):
            a = i * TAU / RAYS
            far = 2.45 if i % 2 else 2.05
            f.tube("fire" if i % 2 else "glow", [(0.19 * math.cos(a), 0.19 * math.sin(a), 0.1), (0.37 * math.cos(a), 0.37 * math.sin(a), 1.45),
                                                 (0.52 * math.cos(a), 0.52 * math.sin(a), far)], [0.035, 0.075, 0.004], 6)


def blast(f, a, b, strong):
    """All the light there is, from `a` to `b`, drawn flat before the viewer."""
    x = SHEET[:3, :3].T @ (b - a)
    long, way = math.hypot(x[0], x[1]), math.degrees(math.atan2(x[1], x[0]))
    s = max(strong, 1e-4)
    with f.frame(move(*(a + SHEET[:3, 2] * (1.6 if strong > 0 else 0))), SHEET, turn("z", way), scale(1 if strong > 0 else 1e-4, s, 1)):
        for mat, w0, w1, end, z in (("fire", 0.24, 0.74, 1.0, 0.0), ("glow", 0.17, 0.54, 1.04, 0.04), ("figure", 0.09, 0.28, 1.0, 0.08)):
            tips = [(long * end, w1 * 0.92), (long * end * 0.93, w1 * 0.6), (long * end * 1.03, w1 * 0.3), (long * end * 0.94, 0.0),
                    (long * end * 1.03, -w1 * 0.34), (long * end * 0.92, -w1 * 0.62), (long * end, -w1 * 0.95)]
            f.plate(mat, [(0, w0), *tips, (0, -w0)], 0.03, z)
    flare(f, SHEET, b + SHEET[:3, 2] * 1.8, 0.95 * strong)


def gull(f, wings, flap, head):
    """It sits looking along -x. `wings` 0 folded, 1 spread."""
    f.ball("gull", (0, 0, 0.2), (0.33, 0.17, 0.18), 20, turn("y", 12))
    f.plate("wing", [(0.2, 0.05), (0.52, 0.1), (0.54, -0.02), (0.2, -0.08)], 0.04, 0.2)
    with f.frame(move(-0.26, 0, 0.36), turn("z", head)):
        f.ball("gull", (0, 0, 0), 0.14, 18)
        f.rod("amber", (-0.1, 0, -0.01), (-0.32, 0, -0.05), 0.05, 0.012, 10)
        for s in (-1, 1):
            f.ball("pupil", (-0.07, s * 0.115, 0.03), 0.032, 8)
    for s in (-1, 1):
        with f.frame(move(-0.1, s * 0.13, 0.27), turn("z", s * 88 * wings), turn("y", -flap * wings - 6), turn("x", s * 70 * (1 - wings))):
            f.plate("wing", [(0, -0.13), (0.3, -0.16), (0.74, -0.02), (0.3, 0.12), (0, 0.13)], 0.035)
            f.plate("pupil", [(0.56, -0.08), (0.76, -0.02), (0.56, 0.04)], 0.04)
    for s in (-1, 1):
        f.rod("amber", (0.02, s * 0.07, 0.06), (0.02, s * 0.07, -0.08), 0.022, segs=6)


def lens_boss(**pose):
    p = {**REST, **pose}
    f = Foe()
    on = lambda m, *q: (m @ [*q, 1])[:3]
    body = move(*p["at"]) @ move(0, 0, DECK) @ turn("z", p["look"]) @ turn("y", p["tilt"]) @ turn("x", p["lean"])
    with f.frame(body):
        # The keeper's room under the gallery, with a ring of windows
        f.lathe("iron", [(0.03, -1.0), (0.5, -1.0), (0.98, -0.9), (1.06, -0.8), (0.03, -0.8)], 40)
        f.lathe("white", [(1.04, -0.82), (1.22, -0.2), (1.22, -0.12)], 48)
        f.lathe("roof", [(1.05, -0.84), (1.13, -0.82), (1.17, -0.7), (1.08, -0.69)], 48)
        for i in range(12):
            a = (i + 0.5) / 12 * TAU
            kept = i in (6, 7)
            with f.frame(turn("z", math.degrees(a)), move(1.165, 0, -0.42), turn("y", 106)):
                arch = [(0.2, -0.13), (0.2, 0.13)] + [(-0.06 - 0.13 * math.sin(q), 0.13 * math.cos(q)) for q in np.linspace(0, math.pi, 7)]
                f.plate("brass", [(x * 1.22, y * 1.36) for x, y in arch], 0.04)
                f.plate("hole", arch, 0.04, 0.02)
                with f.frame(shown(p["windows"] > 0.75 or (kept and p["windows"] > 0.25))):
                    f.plate("fire" if kept else "glow", arch, 0.04, 0.035)
        # The gallery, open before the eye
        f.lathe("iron", [(1.1, -0.18), (1.82, -0.12), (1.9, -0.06), (1.9, 0.0), (0.03, 0.02)], 52)
        f.lathe("roof", [(1.88, -0.1), (1.95, -0.1), (1.95, 0.03), (1.88, 0.03)], 52)
        for z, r in ((0.3, 0.025), (0.56, 0.04)):
            with f.frame(move(0, 0, z)):
                f.ring("white", 1.84, r, (-132, 132), 44, 8)
        for i in range(13):
            a = math.radians(-132 + i * 22)
            f.rod("white", (1.84 * math.cos(a), 1.84 * math.sin(a), 0), (1.84 * math.cos(a), 1.84 * math.sin(a), 0.6), 0.035, segs=8)
        # The great lens
        with f.frame(move(0, 0, 0.08), scale(1.1)):
            hive(f, p)
            f.lathe("brass", [(0.86, -0.06), (1.0, -0.06), (1.0, 0.05), (0.86, 0.05)], 40)
        with f.frame(aim((-1.06, 0, 1.5), (-1, 0, 0))):
            with f.frame(scale(0.95)):
                eye(f, dict(spin=p["spin"], lamp=p["lamp"], iris=1.0, crack=p["crack"], gather=p["gather"], beam=0.0))
                # Its middle is lit, with a pupil in it, and shuts with blades of its own
                f.lathe("brass", [(0.66, 0.44), (0.78, 0.44), (0.78, 0.58), (0.72, 0.66), (0.66, 0.62), (0.66, 0.44)], 36)
                with f.frame(move(0, 0, 0.54), shown(p["lamp"] >= 0.5)):
                    f.plate("glow", [(0.67 * math.cos(q), 0.67 * math.sin(q)) for q in np.arange(30) / 30 * TAU], 0.02)
                f.plate("glass2", [(0.67 * math.cos(q), 0.67 * math.sin(q)) for q in np.arange(30) / 30 * TAU], 0.02, 0.51)
                hole = 0.03 + 0.62 * p["iris"]
                with f.frame(move(0, 0, 0.6)):
                    iris(f, 0.67, hole)
                with f.frame(move(0, 0, 0.64), scale(max(min(hole / 0.46, 1.0), 0.06))):
                    f.plate("pupil", [(0.31 * math.cos(q), 0.31 * math.sin(q)) for q in np.arange(24) / 24 * TAU], 0.02)
                    f.plate("figure", [(0.13 + 0.1 * math.cos(q), 0.11 + 0.1 * math.sin(q)) for q in np.arange(14) / 14 * TAU], 0.02, 0.02)
                with f.frame(move(0, 0, 0.48), scale(0.68, 0.68, 1)):
                    cracks(f, p["crack"], lambda r: 0.2)
                # A storm shutter over it, which serves as a brow
                q = np.radians(np.linspace(-58, 58, 16) + p["frown"])
                f.plate("roof", [(1.52 * math.cos(a), 1.52 * math.sin(a)) for a in q] + [(1.14 * math.cos(a), 1.14 * math.sin(a)) for a in q[::-1]],
                        0.14, 0.4)
                f.rivets("brass", [(1.33 * math.cos(a), 1.33 * math.sin(a), 0.47) for a in q[1::3]], 0.06)
        for side, high, r in ((56, 2.2, 1.3), (-56, 2.2, 1.3), (80, 1.42, 1.5), (-80, 1.42, 1.5)):
            a = math.radians(180 + side)
            with f.frame(aim((r * math.cos(a), r * math.sin(a), high), (math.cos(a), math.sin(a), 0.25 if high > 2 else 0.0))):
                eyelet(f, min(p["iris"] * 1.25, 1.0))
        # The lantern: a floor, six posts, and in it the lamp that goes round
        f.lathe("roof", [(0.8, 2.56), (1.02, 2.62), (1.08, 2.7), (1.08, 2.78), (0.03, 2.8)], 44)
        for i in range(6):
            a = (i + 0.5) * TAU / 6
            f.rod("brass", (0.92 * math.cos(a), 0.92 * math.sin(a), 2.76), (0.92 * math.cos(a), 0.92 * math.sin(a), 3.44 + p["up"]), 0.04, segs=8)
        with f.frame(move(0, 0, 3.08)):
            with f.turning("z", p["round"] * 360 - 30 - p["look"]):
                f.lathe("brass", [(0.03, -0.3), (0.5, -0.3), (0.5, -0.2), (0.3, -0.18), (0.3, 0.2), (0.5, 0.22), (0.5, 0.3), (0.03, 0.3)], 28)
                for s in (0, 180):
                    with f.frame(turn("z", s), aim((0.28, 0, 0), (1, 0, 0))):
                        f.lathe("glass", [(0.3, 0.0), (0.3, 0.12), (0.2, 0.2), (0.03, 0.24)], 24)
                        f.lathe("brass", [(0.27, -0.05), (0.34, -0.05), (0.34, 0.14), (0.27, 0.14)], 24)
            for s in (0, 180):
                with f.frame(turn("z", p["round"] * 360 - 30 - p["look"] + s), aim((0.5, 0, 0), (1, 0, 0))):
                    beam(f, p["light"])
    lamp = on(body, 0, 0, 3.08)
    blast(f, lamp + unit(AIM - lamp) * 0.3, AIM, p["blast"])
    # The roof
    t = p["off"]
    own = body @ move(0, 0, 3.42 + p["up"])
    if t > 0:
        x, y, z, fore, side = p["roof"]
        a = own[:3, 3]
        own = move(*(a + (v(x, y, z) - a) * t)) @ turn("z", p["look"]) @ turn("y", p["tilt"] + (fore - p["tilt"]) * t) @ turn("x",
            p["lean"] + (side - p["lean"]) * t)
    with f.frame(own):
        f.lathe("roof", [(0.03, 0.02), (1.2, 0.0), (1.27, 0.03), (1.27, 0.1), (1.12, 0.16), (1.06, 0.3), (0.86, 0.52), (0.5, 0.7), (0.22, 0.76)], 48)
        for i in range(10):
            a = i / 10 * TAU
            f.tube("roof2", [(r * math.cos(a), r * math.sin(a), z) for r,
                             z in ((1.15, 0.17), (1.08, 0.3), (0.88, 0.53), (0.52, 0.71), (0.22, 0.78))], 0.035, 6)
        f.lathe("brass", [(0.2, 0.72), (0.24, 0.76), (0.12, 0.84), (0.2, 0.92), (0.2, 1.02), (0.08, 1.12), (0.03, 1.13)], 24)
    perch = on(own, 0, 0, 1.18) * (1 - p["roost"]) + on(body, 0, 0, 3.42) * p["roost"]
    with f.frame(move(*(perch + v(*p["gull"]))), turn("z", 20)):
        gull(f, p["wings"], p["flap"], p["head"])
    # The weight of its clockwork hangs plumb until it lies on the floor
    hook = on(body, 0, 0, -1.0)
    down = math.acos(min(max((hook[2] - 0.17) / 0.72, 0.0), 1.0)) if hook[2] < 0.72 else 0.0
    with f.frame(aim(hook, v(0.4, 0.92, 0) * math.sin(down) + v(0, 0, -math.cos(down)))):
        f.rod("steel", (0, 0, 0), (0, 0, 0.24), 0.03, segs=8)
        f.lathe("brass", [(0.03, 0.22), (0.06, 0.24), (0.17, 0.32), (0.17, 0.42), (0.04, 0.67), (0.03, 0.72)], 16)
    for i, (x, y) in enumerate(PILES):
        out = unit(v(x, y, 0))
        g = math.radians(p["give"][i])
        side = np.cross(out, (0, 0, 1))
        pile(f, on(body, 0, 0, -0.5) + out * 1.05, v(x, y, 0) + out * p["slide"][i] + v(0, 0, p["lift"][i]),
             (out * 0.8 + v(0, 0, 1)) * math.cos(g) + side * math.sin(g))
    # Splinters
    sight = body @ aim((-1.06, 0, 1.5), (-1, 0, 0))
    for i in range(SHARDS):
        a = i * 2.4
        t = min(p["shards"] * (1.0 + 0.5 * (i % 3)), 1.0)
        start = on(sight, 0.75 * math.cos(a), 0.75 * math.sin(a), 0.45)
        end = v(-1.9 - 0.33 * (i % 4), -1.35 + 0.33 * (i % 7), 0.2)
        r = (0.2 + 0.08 * (i % 3)) * min(t * 8, 1.0)
        with f.frame(move(*(start + (end - start) * t + v(0, 0, 1.6 * t * (1 - t)))),
                     turn((math.cos(a), math.sin(a), 0.4), (1 - t) * (300 + 90 * (i % 3)) + 8), scale(max(r, 1e-4))):
            f.plate("glass" if i % 2 else "glass2", [(1, 0), (-0.5, 0.8), (-0.7, -0.6)], 0.22)
    places = dict(lamp=(lamp, 0.3, 0.7, 55), eye=(on(sight, 0, 0, 0.8), -0.25, 0.9, 70), floor=(v(0.9, -1.6, 0.4), 0.6, 0.3, 25),
                  aim=(AIM + SHEET[:3, 0] * 0.3, 0.15, 0.8, 65))
    steam(f, SHEET, EDGE, places, "lamp", p["puffs"], 3)
    return f


def idle(i):
    """The beam goes round. The rings of the lens turn, two feet feel for a better hold, and the gull looks about."""
    t = i / 24
    s, c = math.sin(TAU * t), math.cos(TAU * t)
    lift = [0.0] * 6
    for k, start in ((3, 2), (1, 13)):
        q = (i - start) / 8
        lift[k] = 0.24 * math.sin(math.pi * q) ** 2 if 0 < q < 1 else 0.0
    return dict(round=t / 2, spin=t, iris=0.8 - 0.14 * (1 - c) / 2, at=(0.03 * s, 0, 0.03 * math.sin(2 * TAU * t)), tilt=3 - 0.7 * s, look=14 + s,
                lift=tuple(lift), head=26 * math.sin(TAU * t) * abs(s))


def hit(i):
    """All its eyes shut, the light goes out for a moment, and the gull is up in the air."""
    if i in (0, 7):
        return idle(0)
    return dict(
        ways(i, at={0: (0, 0, 0), 2: (0.32, 0.08, -0.22), 4: (-0.04, 0, 0.08), 5: (-0.08, 0, 0.03), 7: (0, 0, 0)},
             tilt={0: 3, 1: 12, 2: 14, 4: -2, 5: 0, 7: 3}, look={0: 14, 2: 24, 5: 11, 7: 14}, lean={0: 0, 2: 6, 4: -4, 7: 0},
             iris={0: 0.8, 1: 0.05, 3: 0.0, 5: 0.5, 7: 0.8}, spin={0: 0, 7: -1}, round={0: 0, 7: 0.5}, frown={0: 13, 2: -8, 5: 6, 7: 13},
             up={0: 0, 2: 0.16, 4: 0.0, 7: 0},
             lift={0: STILL, 2: (0.2, 0, 0, 0.6, 0.3, 0), 4: (0, 0.2, 0, 0, 0, 0), 5: STILL, 7: STILL},
             gull={0: (0, 0, 0), 2: (0.1, 0, 0.12), 4: (0.05, 0, 0.1), 6: (0, 0, 0.02), 7: (0, 0, 0)}, wings={0: 0, 1: 1, 5: 1, 7: 0},
             flap={0: 0, 1: 18, 2: -25, 3: 8, 4: -20, 5: 14, 7: 0}),
        light={1: 0.6, 2: 0.0, 3: 0.35, 4: 0.0, 5: 0.7}.get(i, 1.0), windows=0.0 if i in (2, 4) else 1.0,
    )


def strike(i):
    """The beam goes round faster and faster while the lens drinks light; then it stops, and all of it is pointed at one."""
    if i in (0, 13):
        return idle(0)
    return dict(
        ways(i, at={0: (0, 0, 0), 4: (0.24, 0, -0.32), 6: (0.28, 0, -0.36), 7: (-0.1, 0, 0.06), 9: (0.0, 0, 0.03), 12: (0, 0, 0), 13: (0, 0, 0)},
             tilt={0: 3, 5: 8, 6: 9, 7: -2, 9: 0, 12: 3, 13: 3}, look={0: 14, 5: 17, 7: 13, 9: 12, 12: 14, 13: 14},
             iris={0: 0.8, 4: 0.4, 6: 0.22, 7: 1.0, 9: 0.95, 12: 0.8, 13: 0.8}, spin={0: 0, 3: 0.3, 7: 2.0, 10: 2.8, 13: 3.0},
             round={0: 0, 3: 0.3, 6: 1.25, 7: 1.5, 9: 1.55, 12: 1.96, 13: 2.0}, frown={0: 13, 5: 24, 7: 20, 13: 13},
             up={0: 0, 5: 0, 6: 0.04, 7: 0.14, 9: 0.08, 11: 0, 13: 0},
             lift={0: STILL, 3: (0, 0, 0, 0.3, 0, 0), 5: STILL, 13: STILL}, light={0: 1, 3: 0.85, 6: 0.35, 7: 0, 9: 0, 12: 0.95, 13: 1},
             gull={0: (0, 0, 0), 6: (0, 0, 0), 7: (0.15, 0, 0.0), 9: (0.1, 0, 0.04), 12: (0, 0, 0), 13: (0, 0, 0)},
             wings={0: 0, 5: 0, 7: 1, 10: 1, 12: 0, 13: 0}, flap={0: 0, 6: 0, 7: 12, 8: -18, 9: 10, 10: -14, 12: 0, 13: 0}),
        gather=min(i / 6.4, 1.0) if i < 7 else 0.0, blast={7: 1.0, 8: 0.82, 9: 0.45, 10: 0.16}.get(i, 0.0),
        puffs=burst(i, 7, 5.5, ("aim", 0.45, 0.6), ("lamp", 0.36, 1.0)),
    )


def fall(i):
    """The light flickers and goes out, the piles give way one after the other, the roof slides off. When all is still the gull comes back, and
    somebody inside lights a lamp.
    """
    slid = (-0.2, -0.3, 0.05, -0.2, 0.0, 0.05)
    return dict(
        ways(i, at={0: (0, 0, 0), 1: (0.2, 0, 0.06), 3: (0.24, 0, 0.0), 5: (0.12, 0, -0.35), 8: (-0.08, 0, -1.02), 9: (-0.08, 0, -0.9),
                    10: (-0.08, 0, -0.98), 15: (-0.08, 0, -0.98)}, tilt={0: 3, 2: 13, 4: 6, 6: 10, 8: -8, 10: -5, 12: -9, 15: -9},
                    look={0: 14, 3: 22, 8: 20, 15: 21},
             lean={0: 0, 3: 6, 6: -10, 9: -9, 12: -17, 15: -17}, iris={0: 0.8, 1: 0.1, 3: 1.0, 6: 0.6, 9: 0.7, 13: 0.34, 15: 0.3},
             spin={0: 0, 4: 0.9, 8: 1.3, 15: 1.4}, round={0: 0, 4: 0.8, 7: 1.1, 15: 1.15}, frown={0: 13, 2: -8, 6: -16, 15: -18},
             crack={0: 0, 1: 0.4, 3: 0.75, 5: 1, 15: 1}, shards={0: 0, 2: 0, 8: 1, 15: 1},
             up={0: 0, 2: 0.16, 4: 0.05, 5: 0, 15: 0}, off={0: 0, 5: 0, 9: 1, 15: 1},
             roof={0: (1.0, -0.5, 4.4, 0, 0), 5: (1.0, -0.5, 4.4, 0, 0), 7: (1.55, -1.1, 2.6, 40, 10), 9: (1.62, -1.25, 0.95, 62, 0),
                   10: (1.66, -1.25, 1.02, 50, 0), 11: (1.64, -1.25, 0.97, 56, 0), 15: (1.64, -1.25, 0.97, 56, 0)},
             slide={0: STILL, 4: STILL, 8: slid, 15: slid}, give={0: STILL, 4: STILL, 6: (40, 0, 0, 0, 0, 0), 8: (88, 26, 0, 0, 24, 0),
                 11: (98, 66, 34, 0, 50, 34), 15: (98, 66, 34, 0, 50, 34)},
             roost={0: 0, 4: 0, 9: 1, 15: 1}, gull={0: (0, 0, 0), 1: (0.1, 0, 0.0), 4: (0.9, 0, -0.1), 7: (1.3, 0, 0.9), 10: (0.7, 0, 1.0),
                                                    13: (0, 0, 0), 15: (0, 0, 0)}, wings={0: 0, 1: 1, 12: 1, 14: 0, 15: 0},
                                                    head={0: 0, 13: 0, 15: 30}),
        flap=((45 if i > 4 else 4) if i % 2 else -18) if 0 < i < 13 else 0.0,
        light={0: 1.0, 1: 0.7, 2: 0.0, 3: 0.85, 4: 0.3, 5: 0.0, 6: 0.55}.get(i, 0.0), lamp=0.0 if i in (2, 5) or i >= 7 else 1.0,
        windows=1.0 if i in (0, 1, 3, 4, 6) else 0.0 if i < 13 else 0.5,
        puffs=burst(i, 7, 6, ("lamp", 0.5, 0.2), ("eye", 0.42, 0.8), ("floor", 0.42, 1.4)),
    )


STUFFS = dict(SIGHT, white=stuff((250, 240, 222), (84, 60, 56), 0.75, 0.25), roof=stuff((222, 62, 50), (80, 10, 14), 1.0, 0.42),
              roof2=stuff((170, 38, 38), (70, 8, 12), 1.0, 0.4),
              gull=stuff((255, 252, 244), (70, 66, 80), 0.5, 0.1), wing=stuff((196, 204, 220), (52, 56, 78), 0.8, 0.2))
FOES = {"lens_boss": dict(make=lens_boss, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), stuffs=STUFFS, boss=True, **VIEW)}
