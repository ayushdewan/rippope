"""The lighthouse lens from the shop in Shutterglass Exchange, let out of its lantern. It hangs low between six high knees, like dividers walking
over a chart, and its bull's-eye never leaves the hero: rings of glass that turn against each other around a lamp behind an iris.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from bestiary import turned
from kit import TAU, Foe, aim, curve, ears, move, scale, stuff, turn, unit, v
from loco import burst, shown, steam, ways
from steam import facing

# Feet, seen from above, and how high their knees are. None stands before the eye: near ones first, from front to back, then the far ones.
FEET = [(0.25, -1.95), (1.5, -2.0), (2.8, -0.6), (-2.65, 0.75), (-1.1, 2.15), (1.2, 2.3)]
KNEES = (4.15, 4.6, 4.15, 4.85, 4.35, 3.7)
# Where the lower bars of the near legs lie when they have come off: the upper end, then the point.
LYING = {0: ((-3.0, -1.2, 0.3), (1.2, -1.9, 0.26)), 1: ((2.65, 0.6, 0.2), (-0.5, -1.9, 0.5))}
HANG = 1.1  # the lower edge of the glass above the floor
STILL = (0.0,) * 6
VIEW = dict(yaw=30, raised=8, room=(40, 14, 6))
SHEET = facing(VIEW["yaw"], VIEW["raised"])
EDGE = (-3.0, 2.7, 5.5)
REST = dict(
    at=(0.0, 0.0, 0.0),  # where the body hangs, away from its usual place
    tilt=6.0,  # the eye raised
    look=14.0,  # and turned toward the viewer
    lean=0.0,  # the body rolled about the line of sight
    spin=0.0,  # the rings; at every whole number everything stands where it began
    iris=0.62,  # 0 shut, 1 wide open
    lamp=1.0,  # below a half it is out
    lift=STILL,  # how far each foot is off the floor
    slide=STILL,  # and how far it has slid away from the body
    give=STILL,  # knees that have given way: 0 upright, 90 lying on the side
    off=(0.0, 0.0),  # the lower bars of the two near legs coming off, 1 on the floor
    gather=0.0,  # light drawn in: 0 none, then from the rim to the middle at 1
    beam=0.0,
    crack=0.0,  # 0..1, from one blow across all the glass
    shards=0.0,  # 0..1, on their way to the floor
    puffs=(),
)
PUFFS, SHARDS, RAYS = 3, 9, 10
FOCUS = 2.0  # how far before the eye its light comes together


def iris(f, r, hole, n=8):
    """Blades that close around a hole, about z."""
    turn_ = (1 - hole / r) * 1.1
    inner = [v(math.cos(turn_ + i * TAU / n), math.sin(turn_ + i * TAU / n), 0)[:2] * max(hole, 0.03) for i in range(n)]
    ends = []
    for i in range(n):
        a, b = inner[i], inner[(i + 1) % n]
        d = (b - a) / np.linalg.norm(b - a)
        q = a.dot(d)
        ends.append(a + d * (-q + math.sqrt(q * q - a.dot(a) + r * r)))
    for i in range(n):
        j, k = (i + 1) % n, (i + 2) % n
        a, b = (math.atan2(*ends[q][::-1]) for q in (i, j))
        b += TAU if b < a else 0
        rim = [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(a, b, 6)]
        with f.frame(move(0, 0, 0.012 * (i % 2)), turn((*(inner[j] / np.linalg.norm(inner[j])), 0), 5)):
            f.plate("black", [tuple(inner[j]), *rim, tuple(inner[k])], 0.02)


def surface(r):
    """How far the glass of the eye stands out, that far from its middle."""
    return 0.28 if r > 0.87 else 0.42 if r > 0.69 else 0.56


def cracks(f, far, high):
    """`far` 0..1 over a glass of radius 1 that looks along z; `high` says how far the glass stands out at a distance from its middle."""
    # Cracks run out from one blow, and pieces are missing where they meet
    hurt = v(0.38, -0.52)
    ends = [(1.06 * math.cos(a), 1.06 * math.sin(a)) for a in np.radians([-6, 38, 100, 160, 215, 262, 305])]
    for end in ends:
        at = [hurt + (v(*end) - hurt) * t + v(-(end[1] - hurt[1]), end[0] - hurt[0]) * q for t, q in ((0, 0), (0.24, 0.09), (0.45, -0.06), (0.72, 0.07), (1.0, 0.0))]
        for i, (a, b) in enumerate(zip(at, at[1:])):
            b = a + (b - a) * min(max(far * 4 - i, 0.02), 1.0)
            with f.frame(move(*a, max(high(np.linalg.norm(a)), high(np.linalg.norm(b))) + 0.02), shown(far * 4 > i)):
                f.beam("hole", (0, 0, 0), (*(b - a), 0), 0.05 if i < 2 else 0.035, 0.03)
    for x, y, r, a in ((0.42, -0.6, 0.27, 10), (0.88, -0.2, 0.19, 60), (-0.1, -0.88, 0.17, 130), (-0.75, 0.42, 0.2, 30)):
        with f.frame(move(x, y, high(math.hypot(x, y)) + 0.015), turn("z", a), scale(max(min(far * 3 - 1, 1.0), 1e-4))):
            f.plate("hole", [(r, 0.1 * r), (0.2 * r, 0.75 * r), (-0.9 * r, 0.3 * r), (-0.5 * r, -0.6 * r), (0.35 * r, -0.8 * r)], 0.02)


def eye(f, p):
    """The bull's-eye, looking along z with x up."""
    s = p["spin"] * 360
    # The bezel is a wheel that the clockwork turns
    n = 32
    with f.turning("z", s / n * 2):
        f.annulus("brass", [(r * math.cos((i + k) / n * TAU), r * math.sin((i + k) / n * TAU)) for i in range(n) for k, r in ((-0.27, 1.27), (-0.16, 1.36), (0.16, 1.36), (0.27, 1.27))], 1.1, 0.16)
    f.lathe("brass", [(1.08, 0.0), (1.2, 0.0), (1.2, 0.14), (1.1, 0.2), (1.08, 0.2), (1.08, 0.0)], 48)
    f.lathe("hole", [(0, 0.0), (1.1, 0.0)], 40)
    for mat, r0, r1, z, bars, way in (("glass", 0.88, 1.08, 0.0, 8, 1), ("glass2", 0.7, 0.87, 0.14, 6, -1), ("glass", 0.54, 0.69, 0.28, 5, 1)):
        # A ring as Fresnel cut it, with one steep and one gentle side
        f.lathe(mat, [(r0, z), (r1, z), (r1, z + 0.065), (r0, z + 0.26), (r0, z)], 44, crease=25)
        with f.turning("z", way * s / bars):
            for i in range(bars):
                a = i * TAU / bars
                f.beam("brass", (r0 * math.cos(a), r0 * math.sin(a), z + 0.25), (r1 * math.cos(a), r1 * math.sin(a), z + 0.09), 0.06, 0.07, bevel=0.01)
    f.lathe("brass", [(0.46, 0.3), (0.55, 0.3), (0.55, 0.5), (0.49, 0.56), (0.46, 0.5), (0.46, 0.3)], 32)
    f.lathe("hole", [(0, 0.43), (0.46, 0.43)], 28)
    with f.frame(move(0, 0, 0.44), shown(p["lamp"] >= 0.5)):
        for mat, r, z in (("glow", 0.46, 0.0), ("fire", 0.1, 0.01)):
            f.plate(mat, [(r * math.cos(q), r * math.sin(q)) for q in np.arange(24) / 24 * TAU], 0.01, z)
    with f.frame(move(0, 0, 0.47)):
        iris(f, 0.47, 0.03 + 0.42 * p["iris"])
    cracks(f, p["crack"], surface)
    # Light drawn in from all around
    for i in range(RAYS):
        a = (i + 0.5) * TAU / RAYS
        g = min(max(p["gather"] * 1.25 - 0.25 * (i % 2), 0.0), 1.0)
        # Before it is seen it waits inside the glass, or the sheet would keep room for it
        out, z = (1.8 - 1.25 * g, 0.7 - 0.1 * g) if 0 < g < 1 else (0.0, 0.3)
        w = v(math.cos(a), math.sin(a), 0.25)
        with f.frame(move(math.cos(a) * out, math.sin(a) * out, z), scale(max(math.sin(math.pi * g), 1e-4))):
            f.tube("glow", [w * 0.0, w * 0.25, w * 1.0], [0.02, 0.1, 0.004], 6)
    # and thrown out again, to one point
    b = max(p["beam"], 1e-4)
    with f.frame(move(0, 0, 0.5 if p["beam"] > 0.01 else 0.3), scale(b, b, 1.0 if p["beam"] > 0.01 else 1e-4)):
        f.lathe("glow", [(0, 0), (0.44, 0), (0.5, 0.05), (0.13, FOCUS - 0.5), (0, FOCUS - 0.5)], 24)
        for i in range(RAYS):
            a = i * TAU / RAYS
            f.tube("fire", [(0.97 * math.cos(a), 0.97 * math.sin(a), -0.2), (0.03 * math.cos(a), 0.03 * math.sin(a), FOCUS - 0.5)], 0.035, 6)
    with f.frame(move(0, 0, FOCUS if p["beam"] > 0.01 else 0.3), scale(b)):
        f.ball("figure", (0, 0, 0), 0.27, 14)
        for i in range(14):
            a = i * TAU / 14
            far = 1.05 if i % 2 else 0.66
            f.tube("fire" if i % 2 else "glow", [(0.16 * math.cos(a), 0.16 * math.sin(a), 0.05), (far * math.cos(a), far * math.sin(a), -0.12)], [0.1, 0.005], 6)


def hive(f, p):
    """The lens itself, about z from 0 to 2.5: prisms on prisms, held by ribs that turn, the upper half one way and the lower the other."""
    prof = curve([(0.86, 0), (1.12, 0.45), (1.24, 1.05), (1.16, 1.65), (0.82, 2.3)], 12)
    for i, (a, b) in enumerate(zip(prof, prof[1:])):
        up = i >= 6
        r, h = max(a[0], b[0]), (b[1] - a[1])
        f.lathe("glass" if i % 2 else "glass2", [(0, a[1]), (r * 0.84, a[1]), (r + 0.03, a[1] + h * (0.2 if up else 0.62)), (r + 0.03, a[1] + h * (0.38 if up else 0.8)), (r * 0.84, b[1] - 0.01), (0, b[1] - 0.01)], 44, crease=20)
    for half, way in ((prof[:7], -1), (prof[6:], 1)):
        with f.turning("z", way * p["spin"] * 60):
            for i in range(6):
                a = (i + 0.5) * TAU / 6
                f.tube("brass", [(math.cos(a) * (r + 0.05), math.sin(a) * (r + 0.05), z) for r, z in half], 0.045, 8)
    f.lathe("brass", [(1.24, 1.12), (1.33, 1.12), (1.33, 1.24), (1.24, 1.24)], 40, arc=(-138, 138))


def hang(p):
    """Where the body is for a pose."""
    return move(*p["at"]) @ move(0, 0, HANG + 1.2) @ turn("z", p["look"]) @ turn("y", p["tilt"]) @ turn("x", p["lean"]) @ move(0, 0, -1.2)


def hips(body):
    crown = (body @ [0, 0, 2.52, 1])[:3]
    return [crown + unit(v(x, y, 0)) * 0.62 + v(0, 0, -0.05) for x, y in FEET]


def bones():
    """How long the two parts of each leg are."""
    out = []
    for hip, (x, y), high in zip(hips(hang(REST)), FEET, KNEES):
        knee = (hip * 0.42 + v(x, y, 0) * 0.58) * v(1, 1, 0) + v(0, 0, high)
        out.append((np.linalg.norm(knee - hip), np.linalg.norm(knee - v(x, y, 0))))
    return out


BONES = bones()


def leg(f, i, hip, p):
    """Dividers: two bars that keep their length, whatever hip and foot do."""
    x, y = FEET[i]
    out = unit(v(x, y, 0))
    foot = v(x, y, 0) + out * p["slide"][i] + v(0, 0, p["lift"][i])
    a, b = BONES[i]
    way = foot - hip
    d = min(np.linalg.norm(way), (a + b) * 0.999)
    way = unit(way)
    foot = hip + way * d
    along = (a * a - b * b + d * d) / (2 * d)
    high = math.sqrt(max(a * a - along * along, 0.0))
    up = unit(v(0, 0, 1) - way * way[2])
    side = np.cross(way, up)
    g = math.radians(p["give"][i])
    knee = hip + way * along + (up * math.cos(g) + side * math.sin(g)) * high
    knee[2] = max(knee[2], 0.2)
    top = knee
    if i in LYING and p["off"][i] > 0:
        t = p["off"][i]
        end, point = (v(*q) for q in LYING[i])
        fell = 1 - (1 - t) ** 2 if t < 1 else 1.0
        point = foot + (point - foot) * fell
        way = unit(knee + (end - knee) * t**1.5 - point)
        top = point + way * b
        top[2], foot = max(top[2], 0.14), point
        # The upper bar drops and dangles
        rest = unit(out * 0.75 + v(0, 0, -1))
        knee = hip + unit(unit(knee - hip) * (1 - t) + rest * t + out * 0.8 * t * (1 - t)) * a
    turned(f, "brass", hip, knee, [(0.12, 0), (0.15, 0.08), (0.09, 0.16), (0.11, 0.6), (0.08, 0.94), (0.08, 1)], 14)
    turned(f, "brass", top, foot, [(0.09, 0), (0.09, 0.05), (0.14, 0.1), (0.1, 0.45), (0.13, 0.48), (0.13, 0.52), (0.08, 0.55), (0.06, 0.8)], 14)
    turned(f, "steel", top, foot, [(0.075, 0.78), (0.085, 0.82), (0.0, 1.0)], 12)
    for at, r in ((knee, 0.2), (hip, 0.17)):
        with f.frame(aim(at, np.cross(out, (0, 0, 1)))):
            f.lathe("brass", [(0, -r * 0.8), (r * 0.9, -r * 0.8), (r, -r * 0.6), (r, r * 0.6), (r * 0.9, r * 0.8), (0, r * 0.8)], 18)
            f.lathe("iron", [(0, -r), (r * 0.4, -r), (r * 0.4, r), (0, r)], 10)


def lens(**pose):
    p = {**REST, **pose}
    f = Foe()
    body = hang(p)
    before = aim((-0.98, 0, 1.2), (-1, 0, 0))
    with f.frame(body):
        hive(f, p)
        with f.frame(before):
            eye(f, p)
        # Below: the gallery and the clockwork that used to turn it
        f.lathe("iron", [(0, -0.3), (0.5, -0.3), (0.62, -0.12), (0.98, -0.1), (0.98, 0.02), (0, 0.02)], 36)
        # Above: the ventilator
        f.lathe("brass", [(0.86, 2.3), (0.92, 2.34), (0.92, 2.44), (0.72, 2.6), (0.4, 2.78), (0.24, 2.84), (0.22, 3.0), (0.34, 3.06), (0.34, 3.12), (0.2, 3.26), (0.06, 3.36), (0.03, 3.6), (0, 3.6)], 32)
    # The weight of the clockwork hangs plumb, whatever the body does, until it lies on the floor
    hook = (body @ [0, 0, -0.3, 1])[:3]
    down = math.acos(min(max((hook[2] - 0.17) / 0.72, 0.0), 1.0)) if hook[2] < 0.72 else 0.0
    way = v(-0.75, -0.66, 0) * math.sin(down) + v(0, 0, -math.cos(down))
    with f.frame(aim(hook, way)):
        f.rod("steel", (0, 0, 0), (0, 0, 0.24), 0.03, segs=8)
        f.lathe("brass", [(0, 0.22), (0.06, 0.24), (0.17, 0.32), (0.17, 0.42), (0.04, 0.67), (0, 0.72)], 16)
    for i, hip in enumerate(hips(body)):
        leg(f, i, hip, p)
    # Splinters
    sight = body @ before
    for i in range(SHARDS):
        a = i * 2.4
        t = min(p["shards"] * (1.0 + 0.5 * (i % 3)), 1.0)
        start = (sight @ [0.75 * math.cos(a), 0.75 * math.sin(a), 0.45, 1])[:3]
        end = v(-1.75 - 0.33 * (i % 4), -1.5 + 0.37 * (i % 7), 0.24 - 0.03 * (i % 7))
        at = start + (end - start) * t + v(0, 0, 1.6 * t * (1 - t))
        r = (0.2 + 0.08 * (i % 3)) * min(t * 8, 1.0)
        with f.frame(move(*at), turn((math.cos(a), math.sin(a), 0.4), (1 - t) * (300 + 90 * (i % 3)) + 8), scale(max(r, 1e-4))):
            f.plate("glass" if i % 2 else "glass2", [(1, 0), (-0.5, 0.8), (-0.7, -0.6)], 0.22)
    places = dict(eye=((sight @ [0.1, 0, 0.7, 1])[:3], -0.25, 0.95, 70), focus=((sight @ [0, 0, FOCUS, 1])[:3], 0.15, 0.85, 65), top=((body @ [0, 0, 3.3, 1])[:3], 0.6, 0.55, 35))
    steam(f, SHEET, EDGE, places, "eye", p["puffs"], PUFFS)
    return f


def idle(i):
    """The rings turn, the iris breathes, and two feet in turn feel for a better hold. The eye itself keeps still."""
    t = i / 24
    s, c = math.sin(TAU * t), math.cos(TAU * t)
    lift = [0.0] * 6
    for k, start in ((3, 3), (1, 14)):
        q = (i - start) / 8
        lift[k] = 0.3 * math.sin(math.pi * q) ** 2 if 0 < q < 1 else 0.0
    return dict(spin=t, iris=0.62 - 0.17 * (1 - c) / 2, at=(0.05 * s, 0.0, 0.045 * math.sin(2 * TAU * t)), tilt=6 - 0.8 * s, look=14 + 1.2 * s, lift=tuple(lift))


def hit(i):
    """It flinches: the iris snaps shut, the body swings back on its legs and rings on for a while."""
    if i == 7:
        return idle(0)  # after a whole turn every bar stands where another one was, and that one had other strokes
    return ways(
        i, at={0: (0, 0, 0), 2: (0.52, 0.1, -0.3), 4: (0.05, 0, 0.12), 5: (-0.12, 0, 0.05), 7: (0, 0, 0)}, tilt={0: 6, 1: 24, 2: 27, 4: 0, 5: -2, 7: 6}, look={0: 14, 2: 30, 5: 10, 7: 14}, lean={0: 0, 2: 9, 4: -5, 5: -3, 7: 0},
        iris={0: 0.62, 1: 0.05, 3: 0.0, 5: 0.45, 7: 0.62}, spin={0: 0, 2: -0.5, 4: -0.85, 7: -1.0}, lift={0: STILL, 2: (0.2, 0, 0, 0.75, 0.3, 0), 4: (0, 0.2, 0, 0, 0, 0), 5: STILL, 7: STILL},
    )


def strike(i):
    """Light runs together in the glass, the iris closes over it, and then all of it falls on one point, as under a burning glass."""
    if i == 13:
        return idle(0)
    return dict(
        ways(i, at={0: (0, 0, 0), 4: (0.34, 0, -0.34), 6: (0.36, 0, -0.38), 7: (0.04, 0, 0.12), 9: (0.14, 0, 0.05), 13: (0, 0, 0)}, tilt={0: 6, 5: 1, 7: 7, 9: 9, 13: 6}, look={0: 14, 5: 8, 7: 2, 10: 4, 13: 14},
             iris={0: 0.62, 3: 0.3, 6: 0.04, 7: 1.0, 9: 1.0, 11: 0.4, 13: 0.62}, spin={0: 0, 3: 0.3, 7: 2.0, 10: 2.7, 13: 3.0}, lift={0: STILL, 3: (0, 0, 0, 0.3, 0, 0), 5: STILL, 7: STILL, 13: STILL}),
        gather=min(i / 6.4, 1.0) if i < 7 else 0.0, beam={7: 1.0, 8: 0.86, 9: 0.55, 10: 0.2}.get(i, 0.0), puffs=burst(i, 7, 6, ("focus", 0.45, 0.5), ("focus", 0.36, 1.5)),
    )


def fall(i):
    """The glass cracks from one blow, the lamp fails, the legs give way one after the other."""
    slid = (0.1, 0.1, -0.1, -0.2, 0.0, 0.1)
    return dict(
        ways(i, at={0: (0, 0, 0), 1: (0.3, 0, 0.1), 3: (0.36, 0, 0.16), 5: (0.2, 0, -0.1), 8: (0.02, -0.05, -0.8), 9: (0, -0.05, -0.62), 11: (0, -0.05, -0.8), 15: (0, -0.05, -0.8)},
             tilt={0: 6, 2: 20, 4: 10, 6: 14, 8: -6, 10: 2, 12: -9, 15: -9}, look={0: 14, 3: 26, 8: 24, 15: 26}, lean={0: 0, 3: 8, 6: -14, 9: -8, 12: -19, 15: -18},
             iris={0: 0.62, 1: 0.1, 3: 0.95, 6: 0.5, 9: 0.75, 15: 0.8}, spin={0: 0, 4: 0.9, 8: 1.3, 15: 1.4}, crack={0: 0, 1: 0.4, 3: 0.75, 5: 1, 15: 1}, shards={0: 0, 2: 0, 8: 1, 15: 1},
             off={0: (0, 0), 4: (0, 0), 6: (0.25, 0), 9: (1, 0.35), 11: (1, 1), 15: (1, 1)},
             slide={0: STILL, 4: STILL, 8: slid, 15: slid}, give={0: STILL, 7: STILL, 10: (0, 0, 20, 0, 40, 30), 12: (0, 0, 50, 14, 62, 50), 15: (0, 0, 56, 18, 64, 50)}),
        lamp=0.0 if i in (3, 5, 6) or i >= 8 else 1.0, puffs=burst(i, 6, 7, ("eye", 0.45, 0), ("eye", 0.36, 2), ("top", 0.4, 1)),
    )


FOES = {"lens": dict(make=lens, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), **VIEW)}


# ---------------------------------------------------------------------------------------------------------------------
# Three more machines that look at one through a glass: a camera, a telescope and a globe. Each has a body and legs of its own. They share this eye.
# ---------------------------------------------------------------------------------------------------------------------
SIGHT = dict(milk=stuff((238, 249, 238), (46, 74, 80), 0.7, 0.1), pupil=stuff((30, 24, 38), (10, 8, 14), 1.0, 0.0, 0.6),
             amber=stuff((255, 158, 44), (112, 50, 6), 1.0, 0.25),
             azure=stuff((66, 142, 206), (12, 36, 76), 1.0, 0.25), garnet=stuff((206, 58, 52), (76, 10, 16), 1.0, 0.25))


def segment(r, shut, tilt, n=18):
    """What a straight lid covers of a disc: nothing at 0, all of it at 1. `tilt` lowers its end on the side of y."""
    a = math.acos(min(max(1 - 2 * shut, -0.9999), 0.9999))
    return [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(-a, a, n) + math.radians(tilt)]


def stare(f, ring, shade, lid, lids=(0.2, 0.04), frown=14.0, wide=1.0, gaze=(0.0, 0.0), crack=0.0):
    """An eye behind glass that looks along z, with x up. `lids` say how much the upper and the lower one cover, `wide` how large the pupil is."""
    f.lathe(ring, [(1.0, -0.2), (1.26, -0.2), (1.26, 0.16), (1.16, 0.3), (1.02, 0.3), (1.0, 0.24), (1.0, -0.2)], 44)
    f.lathe("milk", [(1.02, -0.04), (0.75, 0.04), (0.4, 0.08), (0.03, 0.09)], 44, crease=170)
    with f.frame(move(gaze[0], gaze[1], 0.08)):
        f.lathe(shade, [(0.62, -0.06), (0.62, 0.03), (0.58, 0.05), (0.2, 0.06)], 36)
        with f.frame(move(0, 0, 0.075), scale(wide, wide, 1)):
            f.plate("pupil", [(0.4 * math.cos(q), 0.4 * math.sin(q)) for q in np.arange(26) / 26 * TAU], 0.02)
        for x, y, r in ((0.24, 0.2, 0.15), (-0.2, -0.2, 0.07)):
            f.plate("figure", [(x + r * math.cos(q), y + r * math.sin(q)) for q in np.arange(16) / 16 * TAU], 0.02, 0.1)
    cracks(f, crack, lambda r: 0.2)
    for shut, turned_ in ((lids[0], frown), (lids[1], 180 + frown * 0.4)):
        edge = segment(1.01, max(shut, 0.004), turned_)
        with f.frame(move(0, 0, 0.25 if turned_ < 90 else 0.235), shown(shut > 0.01)):
            f.plate(lid, edge, 0.03)
            f.beam(ring, (*edge[0], 0.03), (*edge[-1], 0.03), 0.075, 0.05)


def flare(f, sheet, at, size, spikes=11):
    """A flash as a pen draws it: a star that faces the viewer."""
    with f.frame(move(*at), sheet, scale(max(size, 1e-4))):
        for mat, far, near, start, z in (("fire", 1.0, 0.4, 0.0, 0.0), ("glow", 0.74, 0.36, 0.5, 0.05), ("figure", 0.42, 0.24, 0.2, 0.1)):
            tips = [((k + start + q) * TAU / spikes, near if q else far * (1 - 0.22 * (k % 3 == 1))) for k in range(spikes) for q in (0, 0.5)]
            f.plate(mat, [(r * math.cos(a), r * math.sin(a)) for a, r in tips], 0.03, z)


def bend(a, b, la, lb, pole):
    """The elbow between `a` and `b` for two bars of these lengths, on the side of `pole`, and where the hand ends if `b` is too far."""
    w = b - a
    d = min(max(np.linalg.norm(w), abs(la - lb) + 0.02), (la + lb) * 0.998)
    w = unit(w)
    along = (la * la - lb * lb + d * d) / (2 * d)
    side = unit(v(*pole) - w * w.dot(v(*pole)))
    return a + w * along + side * math.sqrt(max(la * la - along * along, 0.0)), a + w * d


# -- the camera -------------------------------------------------------------------------------------------------------
# A studio camera on the three legs of its stand, under a black cloth like a widow under her veil. It sees with the lens on its front board,
# breathes with its bellows and carries the flash pan like a torch. It flashes; when it falls it still takes one last picture.
STAND = [(-1.45, -1.25), (-1.25, 1.35), (1.75, -0.35)]  # near, far, back
HIPS = [(-0.5, -0.42, -0.2), (-0.5, 0.42, -0.2), (0.7, 0.0, -0.2)]
CAMERA = dict(
    at=(0.0, 0.0, 0.0), tilt=3.0, look=15.0, lean=0.0,
    ext=0.0,  # the front board, out on its rails
    nod=0.0, drop=0.0,  # and tipped up, and sunk
    lids=(0.24, 0.05), frown=15.0, wide=1.0, gaze=(0.0, 0.03),
    hand=(-1.45, 1.3, 4.25), pan=-6.0,  # the hand that holds the flash pan, and how far the pan leans to the right
    lost=0.0,  # the pan let go, 1 on the floor
    powder=1.0, flash=0.0,
    lift=(0.0,) * 3, slide=(0.0,) * 3,
    veil=0.0,  # the cloth drawn forward over the bellows
    wave=0.0, blow=(0.0, 0.0), billow=0.0,  # its folds, its hem blown back and up, and air under it
    crack=0.0,
    photo=(0.35, -1.15, 2.9, 0.0, 0.0, 0.0), picture=0.0,  # the last picture: x, y, z, roll, how far it leans back, size; and how far it is developed
    puffs=(),
)
HEAD = 2.3
CAMERA_VIEW = dict(yaw=30, raised=8, room=(116, 14, 12))
CAMERA_EDGE = (-4.3, 3.2, 6.0)
CAMERA_STUFF = dict(SIGHT, bellows=stuff((178, 48, 56), (62, 8, 18), 1.0, 0.4), bellows2=stuff((126, 30, 46), (48, 6, 16), 1.0, 0.5),
                    veil=stuff((86, 76, 112), (18, 12, 28), 1.0, 0.6), hem=stuff((226, 178, 86), (88, 50, 10), 1.0, 0.2, 0.8),
                    sepia=stuff((120, 74, 52), (52, 26, 18), 1.0, 0.3, 0.8))


def stake(f, hip, foot):
    """A leg of the stand: two bars of ash, and between them one with an iron point that slides in and out."""
    way = unit(foot - hip)
    side = unit(np.cross(way, (0.3, 0.1, 1)))
    end = hip + way * 1.35
    low = max(np.linalg.norm(foot - hip) - 0.3, 1.0)
    for s in (-1, 1):
        f.beam("oak", hip + side * s * 0.2, end + side * s * 0.13, 0.11, 0.17, bevel=0.02)
    f.beam("mahogany", foot - way * low, foot - way * 0.3, 0.13, 0.13, bevel=0.02)
    f.beam("brass", end - side * 0.24, end + side * 0.24, 0.2, 0.24, bevel=0.03)
    f.beam("brass", hip + way * 0.55 - side * 0.21, hip + way * 0.55 + side * 0.21, 0.07, 0.1)
    turned(f, "brass", foot - way * 0.5, foot - way * 0.22, [(0.1, 0), (0.13, 0.1), (0.13, 0.7), (0.08, 1)], 14)
    turned(f, "steel", foot - way * 0.24, foot, [(0.075, 0), (0.075, 0.3), (0.0, 1)], 10)


def shroud(f, head, p):
    """The dark cloth: it lies on the box and hangs in folds from its edges; what reaches the floor spreads there."""
    x0, x1, w, top = 0.42 - 1.25 * p["veil"], 1.62, 1.16, 2.36
    plan = np.array([(x0, -w), (x1 - 0.35, -w), (x1 - 0.1, -w + 0.1), (x1, -w + 0.35), (x1, w - 0.35), (x1 - 0.1, w - 0.1), (x1 - 0.35, w), (x0, w)])
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(plan, axis=0), axis=1))])
    n = 72
    u = np.linspace(0, 1, n + 1)
    line = np.stack([np.interp(u * far[-1], far, plan[:, k]) for k in (0, 1)], 1)
    out = np.gradient(line, axis=0)
    out = np.stack([out[:, 1], -out[:, 0]], 1)
    out = np.array([np.convolve(np.pad(out[:, k], 4, "edge"), np.ones(9) / 9, "valid") for k in (0, 1)]).T
    out /= np.linalg.norm(out, axis=1)[:, None]
    # From the front edge of the box on it slopes down to the front board
    high = top - np.clip(0.42 - line[:, 0], 0, 2) * 0.42
    m = head[:3, :3]
    put = lambda x, y, z: np.stack([x, y, z], 1) @ m.T + head[:3, 3]
    ridge = put(np.clip(line[:, 0], x0, x1 - 0.5), line[:, 1] * 0.0, high + 0.07 + 0.12 * p["billow"])
    edge = put(line[:, 0] * 1.0 - out[:, 0] * 0.08, line[:, 1] - out[:, 1] * 0.08, high + 0.05 + 0.08 * p["billow"])
    brim = put(line[:, 0] + out[:, 0] * 0.03, line[:, 1] + out[:, 1] * 0.03, high - 0.06)
    way = np.column_stack([out, np.zeros(n + 1)]) @ m.T
    way[:, 2] = 0
    rows = [ridge, edge, brim]
    fold = np.sin(u * TAU * 9 + 0.6 + 0.5 * np.sin(p["wave"] * TAU + u * 5)) + 0.35 * np.sin(u * TAU * 5 + 1)
    long = 3.2 + 0.1 * np.sin(u * TAU * 9 + 2)
    for t in np.linspace(0, 1, 9)[1:]:
        q = brim + way * ((0.42 + 0.9 * p["billow"]) * t**1.2 + 0.13 * fold * min(t * 1.6, 1))[:, None]
        q[:, 2] -= long * t * (1 - 0.32 * p["billow"] * t)
        q += v(p["blow"][0], 0, p["blow"][1]) * t**1.7
        under = np.maximum(0.05 + 0.03 * (1 - t) - q[:, 2], 0)
        q = q + way * (under * (0.32 + 0.1 * fold))[:, None]
        q[:, 2] = np.maximum(q[:, 2], 0.05 + 0.03 * (1 - t) + 0.03 * (fold + 1.3) * (under > 0))
        rows.append(q)
    k = n + 1
    f.add("veil", np.vstack(rows), [t for r in range(len(rows) - 1) for i in range(n) for a in (r * k + i,) for t in ((a, a + k, a + 1),
          (a + 1, a + k, a + k + 1))], True)
    border = [r[0] for r in rows[1:]] + list(rows[-1][1:-1]) + [r[-1] for r in rows[:0:-1]]
    f.tube("hem", border, 0.045, 6)


def folds(f, a, b, sizes, n=8):
    """Bellows between two frames that look along z, half as wide there as `sizes` say. They bend with the front board."""
    p0, p1, d0, d1 = a[:3, 3], b[:3, 3], a[:3, 2], b[:3, 2]
    far = np.linalg.norm(p1 - p0)
    corner = [(-1, -0.86), (-1, 0.86), (-0.86, 1), (0.86, 1), (1, 0.86), (1, -0.86), (0.86, -1), (-0.86, -1)]
    rows = []
    for i in range(2 * n + 1):
        t = i / (2 * n)
        at = (2 * t**3 - 3 * t**2 + 1) * p0 + (t**3 - 2 * t**2 + t) * d0 * far + (-2 * t**3 + 3 * t**2) * p1 + (t**3 - t**2) * d1 * far
        x, y = (unit(a[:3, k] * (1 - t) + b[:3, k] * t) for k in (0, 1))
        r = (sizes[0] * (1 - t) + sizes[1] * t) * (1.0 if i % 2 else 0.84)
        rows.append([at + (x * c + y * s) * r for c, s in corner])
    for i in range(2 * n):
        ring = np.vstack([rows[i], rows[i + 1]])
        f.add("bellows" if i % 2 else "bellows2", ring, [t for k in range(8) for j in ((k + 1) % 8,) for t in ((k, j, k + 8), (j, j + 8, k + 8))])


def camera(**pose):
    p = {**CAMERA, **pose}
    f = Foe()
    head = move(*p["at"]) @ move(0, 0, HEAD) @ turn("z", p["look"]) @ turn("y", p["tilt"]) @ turn("x", p["lean"])
    on = lambda m, *q: (m @ [*q, 1])[:3]
    x = -0.95 - p["ext"]
    board = move(x, 0, 1.17 - p["drop"]) @ turn("y", p["nod"])
    with f.frame(head):
        # The bed with its rails; the front board rides on the inner one
        f.block("mahogany", (2.7, 1.5, 0.16), (0.2, 0, 0.02), bevel=0.03)
        f.block("oak", (1.7, 1.0, 0.12), (x + 0.75, 0, 0.13), bevel=0.02)
        for s in (-1, 1):
            f.beam("brass", (-1.12, s * 0.62, 0.13), (1.4, s * 0.62, 0.13), 0.09, 0.07)
        f.lathe("brass", [(0, -0.34), (0.5, -0.34), (0.62, -0.22), (0.62, -0.08), (0, -0.08)], 28)
        # The wheel that sets the focus
        with f.frame(move(-0.55, -0.8, 0.02), turn("x", 90)), f.turning("z", p["ext"] * 60):
            f.gear("brass", 0.3, 0.1, teeth=12, spokes=0)
        # The box
        f.block("mahogany", (0.95, 2.04, 2.1), (1.0, 0, 1.2), bevel=0.04)
        f.block("oak", (0.12, 2.2, 2.26), (0.47, 0, 1.2), bevel=0.03)
        with f.frame(board):
            f.block("mahogany", (0.2, 1.86, 1.86), bevel=0.05)
            for y in (-0.72, 0.72):
                for z in (-0.72, 0.72):
                    with f.frame(move(-0.1, y, z), turn("y", -90)):
                        f.lathe("brass", [(0.12, 0), (0.1, 0.06), (0.02, 0.07)], 12)
            with f.frame(aim((-0.08, 0, 0), (-1, 0, 0))):
                f.lathe("black", [(0.94, 0), (0.94, 0.1), (0.84, 0.14), (0.02, 0.14)], 40)
                f.lathe("brass", [(0.74, 0.12), (0.74, 0.5), (0.8, 0.54), (0.8, 0.62), (0.7, 0.62), (0.7, 0.12)], 40)
                with f.frame(move(0, 0, 0.72), scale(0.76)):
                    stare(f, "brass", "amber", "bellows", p["lids"], p["frown"], p["wide"], p["gaze"], p["crack"])
    folds(f, head @ aim((0.42, 0, 1.2), (-1, 0, 0)), head @ board @ aim((0.1, 0, 0), (-1, 0, 0)), (0.98, 0.84))
    shroud(f, head, p)
    for i, (x_, y_) in enumerate(STAND):
        out = unit(v(x_, y_, 0))
        stake(f, on(head, *HIPS[i]), v(x_, y_, 0) + out * p["slide"][i] + v(0, 0, p["lift"][i]))
    # The arm, and the pan it holds up
    shoulder = on(head, 0.35, 1.12, 0.45)
    elbow, hand = bend(shoulder, v(*p["hand"]), 1.5, 1.5, (0.1, 0.5, -1))
    elbow[2] = max(elbow[2], 0.17)
    turned(f, "brass", shoulder, elbow, [(0.1, 0), (0.12, 0.1), (0.08, 0.2), (0.09, 0.9), (0.07, 1)], 12)
    turned(f, "brass", elbow, hand, [(0.09, 0), (0.11, 0.1), (0.07, 0.2), (0.07, 0.9), (0.06, 1)], 12)
    for at, r in ((elbow, 0.16), (shoulder, 0.17)):
        with f.frame(aim(at, (0.5, -0.86, 0))):
            f.lathe("brass", [(0, -r * 0.8), (r * 0.9, -r * 0.8), (r, -r * 0.6), (r, r * 0.6), (r * 0.9, r * 0.8), (0, r * 0.8)], 16)
    f.ball("brass", hand, 0.17, 14)
    t = p["lost"]
    held = move(*hand) @ turn("z", -30) @ turn("y", p["pan"])
    if t > 0:
        fell = v(-1.95, 1.3, 0.42)
        q = hand + (fell - hand) * t
        q[2] = hand[2] + (fell[2] - hand[2]) * t**2
        held = move(*q) @ turn("z", -30) @ turn("y", p["pan"] + (-57 - p["pan"]) * t)
    with f.frame(held):
        f.rod("oak", (0, 0, -0.42), (0, 0, 0.5), 0.085, 0.07, 12)
        f.lathe("brass", [(0.05, 0.48), (0.14, 0.52), (0.1, 0.64), (0.2, 0.74), (0.05, 0.78)], 14)
        f.block("brass", (1.5, 0.5, 0.09), (0, 0, 0.8), bevel=0.02)
        f.block("brass", (1.5, 0.07, 0.2), (0, -0.24, 0.88), bevel=0.02)
        # A fluted mirror behind the powder
        with f.frame(move(0, 0.24, 0.82), turn("x", 78)):
            for k in range(7):
                q0, q1 = (k - 3.5) * 0.27, (k - 2.5) * 0.27
                high = 0.64 - 0.012 * (k - 3) ** 2
                f.plate("gilt" if k % 2 else "brass", [(q0 * 0.8, 0), (q1 * 0.8, 0), (q1, high - 0.05), ((q0 + q1) / 2, high + 0.04),
                                                       (q0, high - 0.05)], 0.05)
        with f.frame(move(0, 0, 0.86), scale(1, 1, max(p["powder"], 1e-4)), shown(p["powder"] > 0.02)):
            f.ball("figure", (0, -0.04, 0.02), (0.62, 0.2, 0.3), 16)
        spark = on(f.at, 0, -0.1, 1.1)
    flare(f, SHEET, spark + SHEET[:3, 2] * 0.6, p["flash"] * 1.36)
    # The last picture
    x_, y_, z_, roll, lay, size = p["photo"]
    with f.frame(move(x_, y_, z_), SHEET, turn("z", roll), turn("x", -lay), scale(max(size, 1e-4))):
        f.block("paper", (1.16, 1.42, 0.04), bevel=0.0)
        with f.frame(move(0, 0.1, 0.03), shown(p["picture"] > 0.3)):
            f.plate("sepia", [(-0.45, -0.5), (0.45, -0.5), (0.45, 0.5), (-0.45, 0.5)], 0.02)
        with f.frame(move(0, 0.1, 0.05), shown(p["picture"] > 0.6)):
            f.plate("card", [(-0.38, -0.49), (0.38, -0.49), (0.34, -0.22), (0.14, -0.1), (-0.14, -0.1), (-0.34, -0.22)], 0.02)
            f.plate("card", [(0.2 * math.cos(q), 0.07 + 0.22 * math.sin(q)) for q in np.arange(18) / 18 * TAU], 0.02, 0.012)
            f.plate("pupil", [(-0.34, 0.14), (0.24, 0.14), (0.22, 0.3), (0.08, 0.39), (-0.1, 0.38), (-0.2, 0.24), (-0.34, 0.2)], 0.02, 0.024)
            f.plate("gilt", [(-0.12, 0.19), (0.2, 0.19), (0.2, 0.27), (-0.12, 0.27)], 0.02, 0.036)
            f.plate("lake", [(-0.24, -0.2), (0.2, -0.2), (0.17, -0.06), (-0.17, -0.06)], 0.02, 0.024)
    places = dict(pan=(spark, 0.25, 0.9, 60), box=(on(head, -0.4, 0, 2.2), 0.2, 0.6, 55), eye=(on(head @ board, -0.9, 0, 0), -0.2, 0.7, 70))
    steam(f, SHEET, CAMERA_EDGE, places, "box", p["puffs"], 3)
    return f


def camera_idle(i):
    """It breathes with its bellows, the cloth stirs, and once it blinks as a shutter does."""
    t = i / 24
    s, c = math.sin(TAU * t), math.cos(TAU * t)
    blink = {15: 0.55, 16: 1.0, 17: 0.5}.get(i, 0.0)
    return dict(ext=0.11 * (1 - c), wave=t, at=(0.03 * s, 0.0, 0.03 * math.sin(2 * TAU * t)), tilt=3 - 0.8 * s, look=15 + 1.0 * s,
                hand=(-1.45, 1.3, 4.25 + 0.06 * s), pan=-6 + 2.5 * s,
                lids=(0.24 + 0.4 * blink, 0.05 + 0.3 * blink), gaze=(0.0, 0.03 + 0.05 * s), blow=(0.06 * s, 0.0))


def camera_hit(i):
    """The front board is knocked back into the box, the shutter falls, and the cloth flies up."""
    if i in (0, 7):
        return camera_idle(0)
    return ways(
        i, at={0: (0, 0, 0), 2: (0.08, 0.05, -0.14), 4: (0.05, 0, 0.05), 5: (-0.08, 0, 0.02), 7: (0, 0, 0)},
        tilt={0: 3, 1: 15, 2: 17, 4: -2, 5: 0, 7: 3}, look={0: 15, 2: 27, 5: 12, 7: 15}, lean={0: 0, 2: 7, 4: -3, 7: 0},
        ext={0: 0, 1: -0.45, 2: -0.5, 4: 0.3, 5: 0.12, 7: 0}, lids={0: (0.24, 0.05), 1: (0.6, 0.4), 3: (0.62, 0.38), 5: (0.4, 0.12),
            7: (0.24, 0.05)}, frown={0: 15, 2: -6, 4: 0, 7: 15},
        hand={0: (-1.45, 1.3, 4.25), 2: (-0.8, 1.4, 4.5), 4: (-1.65, 1.3, 4.1), 7: (-1.45, 1.3, 4.25)}, pan={0: -6, 2: 22, 4: -20, 5: -12, 7: -6},
        lift={0: (0, 0, 0), 2: (0.35, 0.25, 0), 4: (0, 0, 0.12), 5: (0, 0, 0), 7: (0, 0, 0)},
        blow={0: (0, 0), 1: (-0.42, 0.2), 2: (-0.62, 0.35), 4: (-0.2, 0.1), 5: (-0.1, 0), 7: (0, 0)}, billow={0: 0, 2: 0.2, 4: 0.15, 7: 0},
    )


def camera_strike(i):
    """It draws the cloth over its head as the photographer does, holds still, and lets the powder go in one's face."""
    if i in (0, 13):
        return camera_idle(0)
    return dict(
        ways(i, at={0: (0, 0, 0), 4: (0.36, 0, -0.3), 6: (0.42, 0, -0.34), 7: (-0.24, 0, 0.06), 9: (-0.14, 0, 0.03), 12: (0, 0, 0), 13: (0, 0, 0)},
             tilt={0: 3, 5: -5, 6: -5, 7: 5, 9: 6, 12: 3, 13: 3}, look={0: 15, 5: 18, 7: 5, 9: 8, 12: 15, 13: 15},
             ext={0: 0, 4: -0.42, 6: -0.5, 7: 0.62, 8: 0.58, 10: 0.15, 12: 0, 13: 0}, veil={0: 0, 4: 0.8, 6: 0.9, 7: 0.0, 13: 0},
             lids={0: (0.24, 0.05), 4: (0.42, 0.24), 6: (0.45, 0.3), 7: (0.03, 0.01), 9: (0.06, 0.02), 12: (0.24, 0.05), 13: (0.24, 0.05)},
             frown={0: 15, 5: 24, 7: 10, 13: 15}, wide={0: 1, 5: 0.8, 6: 0.8, 7: 0.5, 9: 0.6, 12: 1, 13: 1},
             hand={0: (-1.45, 1.3, 4.25), 4: (-0.7, 1.5, 4.4), 6: (-0.55, 1.5, 4.4), 7: (-2.13, 1.0, 3.75), 9: (-2.05, 1.05, 3.75),
                   12: (-1.45, 1.3, 4.25), 13: (-1.45, 1.3, 4.25)}, pan={0: -6, 4: 14, 6: 20, 7: -34, 9: -26, 12: -6, 13: -6},
             lift={0: (0, 0, 0), 5: (0, 0, 0), 6: (0.3, 0, 0), 7: (0, 0, 0), 13: (0, 0, 0)},
             blow={0: (0, 0), 5: (0, 0), 7: (0.02, 0.55), 8: (-0.02, 0.45), 10: (-0.05, 0), 12: (0, 0), 13: (0, 0)},
             billow={0: 0, 6: 0, 7: 0.25, 9: 0.18, 12: 0, 13: 0},
             powder={0: 1, 6: 1, 7: 0, 10: 0, 12: 1, 13: 1}),
        flash={7: 1.0, 8: 0.72, 9: 0.3}.get(i, 0.0), puffs=burst(i, 7, 5.5, ("pan", 0.55, 0.2), ("pan", 0.42, 1.2)),
    )


def camera_fall(i):
    """The glass breaks, the legs of the stand slide apart, it comes down on its bed and the cloth settles over it. The picture it took last comes
    out blank and develops on the floor: it is of the one who won.
    """
    way = [(5, 0.35, -1.25, 2.0, 0, 5, 0.0), (6, 0.2, -1.5, 2.3, -10, 8, 0.75), (8, -0.35, -1.75, 2.6, -48, 30, 1.0),
           (10, 0.1, -1.7, 1.85, 34, 38, 1.0), (12, -0.4, -1.55, 0.95, -20, 12, 1.0), (13, -0.35, -1.55, 0.86, -9, 14, 1.0),
           (15, -0.35, -1.55, 0.86, -9, 14, 1.0)]
    apart = (0.4, 0.7, 0.75)
    return dict(
        ways(i, at={0: (0, 0, 0), 1: (0.18, 0, 0.06), 3: (0.2, 0, 0.02), 5: (0.12, 0, -0.7), 7: (0.05, 0, -1.85), 8: (0.05, 0, -1.74),
                    9: (0.05, 0, -1.86), 15: (0.05, 0, -1.86)}, tilt={0: 3, 2: 15, 4: 6, 6: -9, 7: -2, 8: 4, 10: 0, 15: 0},
             look={0: 15, 2: 26, 7: 20, 15: 20}, lean={0: 0, 2: 6, 5: -9, 8: -4, 15: -4},
             ext={0: 0, 1: -0.45, 3: -0.2, 7: 0.1, 9: 0.75, 11: 0.95, 15: 0.95}, nod={0: 0, 7: 0, 10: 16, 12: 13, 15: 13},
             drop={0: 0, 7: 0, 10: 0.24, 15: 0.24},
             lids={0: (0.24, 0.05), 1: (0.55, 0.35), 3: (0.1, 0.02), 6: (0.05, 0.02), 9: (0.35, 0.1), 11: (0.5, 0.2), 12: (0.4, 0.14),
                   14: (0.78, 0.2), 15: (0.78, 0.2)}, frown={0: 15, 2: -10, 6: -22, 15: -14}, wide={0: 1, 2: 0.6, 6: 0.55, 12: 1, 15: 1},
                   crack={0: 0, 1: 0.5, 3: 0.85, 5: 1, 15: 1},
             hand={0: (-1.45, 1.3, 4.25), 2: (-0.95, 1.4, 4.5), 4: (-1.45, 1.4, 4.1), 7: (-1.6, 1.6, 1.8), 9: (-1.5, 1.7, 0.6),
                   10: (-1.5, 1.75, 0.2), 15: (-1.5, 1.75, 0.2)}, pan={0: -6, 2: 20, 4: -12, 15: -12}, lost={0: 0, 3: 0, 8: 1, 15: 1},
             slide={0: (0, 0, 0), 3: (0, 0, 0), 5: (0.2, 0.2, 0.1), 7: apart, 15: apart},
             blow={0: (0, 0), 1: (-0.35, 0.12), 2: (-0.5, 0.2), 3: (-0.45, 0.1), 4: (-0.1, 0), 6: (-0.15, 0.5), 7: (-0.3, 0.7), 8: (-0.25, 0.5),
                   11: (0, 0), 15: (0, 0)}, billow={0: 0, 2: 0.1, 5: 0.25, 7: 0.55, 8: 0.5, 11: 0.08, 13: 0, 15: 0},
                   veil={0: 0, 7: 0, 11: 0.75, 15: 0.75},
             photo={0: (0.35, -1.15, 2.9, 0, 0, 0), 4: (0.35, -1.15, 1.5, 0, 0, 0), **{q[0]: q[1:] for q in way}},
             picture={0: 0, 12: 0, 13: 0.45, 14: 1, 15: 1}),
        puffs=burst(i, 7, 5.5, ("pan", 0.4, 0.3), ("box", 0.36, 1.0), ("pan", 0.3, 2.0)),
    )


FOES["lens_camera"] = dict(make=camera, clips=dict(idle=camera_idle, hit=camera_hit, strike=camera_strike, fall=camera_fall), stuffs=CAMERA_STUFF,
                           **CAMERA_VIEW)


# -- the telescope ---------------------------------------------------------------------------------------------------
# A great spyglass that a walking mount carries before it. The big end is its head; behind it three brass tubes slide out of each other, and that is
# how it strikes: it draws itself in, and then it is suddenly near. After a blow it sees stars.
PAWS = [(-0.75, -1.45), (2.0, -1.35), (-0.75, 1.5), (2.45, 1.45)]  # near front, near back, far front, far back
TUBE = dict(
    at=(0.0, 0.0, 0.0), tilt=19.0, look=15.0, lean=0.0,
    out=0.3,  # how far the tubes are drawn out: 0 not at all, 1 to the end
    sag=(0.0, 0.0, 0.0),  # how far each of the three hangs down from the one that holds it
    cap=112.0,  # the lid of the front glass on its hinge: 0 shut
    lids=(0.2, 0.05), frown=15.0, wide=1.0, gaze=(0.0, 0.03),
    wheel=0.0,  # the circle on its side, in whole turns of a tooth
    tail=0.0,  # the balance weight swung up
    lift=(0.0,) * 4, slide=(0.0,) * 4,
    stars=0.0, round=0.0, fallen=0.0,  # the stars it sees: how large, how far round; and how far they have dropped
    flash=0.0, crack=0.0, puffs=(),
)
BEARING = (1.75, 0.0, 2.75)  # where the mount holds the last tube
TUBE_VIEW = dict(yaw=30, raised=8, room=(176, 12, 10))
TUBE_EDGE = (-4.6, 3.0, 6.0)
STARS = 5
TUBE_STUFF = dict(SIGHT, enamel=stuff((255, 246, 220), (84, 62, 50), 0.7, 0.2), night=stuff((62, 92, 170), (14, 20, 60), 1.0, 0.3),
                  cast=stuff((142, 172, 214), (20, 28, 58), 1.0, 0.5),
                  tube2=stuff((255, 200, 96), (96, 52, 8), 1.0, 0.4))


cut = functools.lru_cache(maxsize=None)(ears)  # the same outlines are laid on in every pose


def skin(f, mat, poly, put, fine=2, smooth=True):
    """A flat outline laid on a round thing: `put` takes the points of the plane, one to a row, to where they lie."""
    p, k, seen, tris = np.array(poly, float), 2**fine, {}, []

    def at(q):
        return seen.setdefault((round(q[0], 6), round(q[1], 6)), len(seen))

    for a, b, c in cut(tuple(map(tuple, p.tolist()))):
        a, b, c = p[a], p[b], p[c]
        g = {(i, j): at(a + (b - a) * i / k + (c - a) * j / k) for i in range(k + 1) for j in range(k + 1 - i)}
        for i in range(k):
            for j in range(k - i):
                tris.append((g[i, j], g[i + 1, j], g[i, j + 1]))
                if i + j < k - 1:
                    tris.append((g[i + 1, j], g[i + 1, j + 1], g[i, j + 1]))
    f.add(mat, put(np.array(list(seen))), tris, smooth)


def star(r, inner=0.42, n=5, start=0.25):
    return [((r if k % 2 == 0 else r * inner) * math.cos((k / 2 / n + start) * TAU),
             (r if k % 2 == 0 else r * inner) * math.sin((k / 2 / n + start) * TAU)) for k in range(2 * n)]


def limb(f, mats, hip, foot, la, lb, pole, r=0.12):
    """A leg of two cast bars with brass at the joints and a point of steel."""
    knee, foot = bend(hip, foot, la, lb, pole)
    knee[2] = max(knee[2], 0.16)
    turned(f, mats[0], hip, knee, [(r * 1.1, 0), (r * 1.5, 0.1), (r * 0.9, 0.22), (r, 0.6), (r * 0.75, 0.92), (r * 0.8, 1)], 14)
    turned(f, mats[0], knee, foot, [(r * 0.8, 0), (r * 1.2, 0.08), (r * 0.8, 0.2), (r * 0.6, 0.82)], 14)
    turned(f, mats[1], knee, foot, [(r * 0.75, 0.78), (r * 0.95, 0.8), (r * 0.95, 0.86), (r * 0.7, 0.88)], 14)
    turned(f, "steel", knee, foot, [(r * 0.55, 0.88), (0.0, 1)], 10)
    for at, q in ((knee, r * 1.55), (hip, r * 1.7)):
        with f.frame(aim(at, np.cross(unit(foot - hip), pole))):
            f.lathe(mats[1], [(0, -q * 0.8), (q * 0.9, -q * 0.8), (q, -q * 0.6), (q, q * 0.6), (q * 0.9, q * 0.8), (0, q * 0.8)], 18)
            f.lathe("iron", [(0, -q), (q * 0.4, -q), (q * 0.4, q), (0, q)], 10)


def sleeve(f, mat, r, long, bead="gilt"):
    """One of the brass tubes, along z, with a bead where the thinner one goes in."""
    f.lathe(mat, [(r - 0.06, 0), (r, 0), (r, long), (r - 0.06, long), (r - 0.06, 0)], 36)
    f.lathe(bead, [(r - 0.05, -0.05), (r + 0.07, -0.05), (r + 0.09, 0.02), (r + 0.07, 0.12), (r - 0.05, 0.12)], 36)


def telescope(**pose):
    p = {**TUBE, **pose}
    f = Foe()
    on = lambda m, *q: (m @ [*q, 1])[:3]
    e, tilt = p["out"], p["tilt"]
    for _ in range(4):
        mount = move(*p["at"]) @ move(*BEARING) @ turn("z", p["look"]) @ turn("y", tilt) @ turn("x", p["lean"]) @ aim((0, 0, 0), (-1, 0, 0))
        second = mount @ move(0, 0, 0.25 + 1.35 * e) @ turn("y", -p["sag"][0])
        third = second @ move(0, 0, 0.15 + 1.2 * e) @ turn("y", -p["sag"][1])
        barrel = third @ move(0, 0, 0.15 + 1.2 * e) @ turn("y", -p["sag"][2])
        # The head lies on the floor and does not sink into it
        flat = math.sqrt(1 - barrel[2, 2] ** 2)
        under = max(1.06 * flat - on(barrel, 0, 0, z)[2] for z in (1.8, 2.36)) + 0.03
        if under <= 0:
            break
        tilt += math.degrees(under / 4.5)
    # The mount: a casting under the tube, a clamp that holds its thin end, and a hoop with rollers that the thick one runs through
    with f.frame(mount):
        f.tube("cast", [(-1.05, 0, -0.45), (-1.12, 0, 0.3), (-1.16, 0, 1.2), (-1.12, 0, 2.3)], [0.2, 0.36, 0.34, 0.2], 18)
        f.beam("cast", (-1.05, 0, 0.0), (-0.4, 0, 0.0), 0.34, 0.3, bevel=0.04)
        f.lathe("brass", [(0.3, -0.16), (0.55, -0.16), (0.55, 0.16), (0.3, 0.16)], 30)
        for s in (-1, 1):
            f.beam("cast", (-1.1, s * 0.12, 2.05), (-0.62, s * 0.72, 2.05), 0.2, 0.2, bevel=0.03)
        with f.frame(move(0, 0, 1.96)):
            f.lathe("cast", [(0.88, 0), (1.04, 0), (1.04, 0.18), (0.88, 0.18), (0.88, 0)], 40)
        # The thin end: the last tube and the glass one looks into
        f.lathe("tube2", [(0.34, -0.5), (0.4, -0.5), (0.4, 1.6), (0.34, 1.6)], 32)
        f.lathe("mahogany", [(0.03, -0.96), (0.3, -0.96), (0.52, -0.84), (0.44, -0.66), (0.44, -0.48), (0.03, -0.48)], 30)
        f.lathe("hole", [(0.28, -0.965), (0.03, -0.965)], 20)
        # The circle that turns it to the stars, with its little wheel
        with f.frame(move(-1.14, -0.42, 1.0), turn("x", 90)):
            with f.turning("z", p["wheel"] * 15):
                f.gear("brass", 0.62, 0.12, teeth=24, spokes=6)
            f.lathe("cast", [(0.14, 0), (0.14, 0.2), (0.03, 0.2)], 14)
        with f.frame(move(-1.6, -0.5, 1.52), turn("x", 90)), f.turning("z", -p["wheel"] * 45):
            f.gear("gilt", 0.24, 0.12, teeth=8, spokes=0)
        # The balance weight behind
        with f.frame(move(-1.05, 0, -0.35), turn("y", -148 + p["tail"])):
            f.rod("steel", (0, 0, 0), (0, 0, 1.0), 0.07, segs=10)
            f.lathe("cast", [(0.05, 0.62), (0.36, 0.66), (0.42, 0.74), (0.42, 0.96), (0.36, 1.04), (0.05, 1.08)], 28)
            f.lathe("brass", [(0.05, 1.06), (0.14, 1.08), (0.14, 1.2), (0.05, 1.24)], 14)
    with f.frame(second):
        sleeve(f, "brass", 0.52, 1.55)
    with f.frame(third):
        sleeve(f, "tube2", 0.65, 1.55)
    with f.frame(barrel):
        sleeve(f, "enamel", 0.82, 1.75)
        for z in (0.5, 1.5):
            f.lathe("brass", [(0.8, z), (0.87, z), (0.87, z + 0.1), (0.8, z + 0.1)], 36)
        f.lathe("brass", [(0.8, 1.7), (0.98, 1.8), (1.02, 1.86), (1.02, 2.2), (0.9, 2.2)], 40)
        # A comet painted on it
        put = lambda q: np.stack([0.835 * np.cos(q[:, 0] / 0.83), 0.835 * np.sin(q[:, 0] / 0.83), q[:, 1]], 1)
        a0 = -1.12
        skin(f, "night", [(a0 + y, 1.2 + x) for x, y in star(0.27, 0.45, start=0.0)], put, 1)
        for y, long, w in ((0.13, 0.3, 0.05), (0.0, 0.46, 0.06), (-0.13, 0.34, 0.05)):
            skin(f, "night", [(a0 + y - w, 1.0), (a0 + y + w, 1.0), (a0 + y * 2.4, 1.0 - long)], put, 1)
        with f.frame(move(0, 0, 2.08), scale(0.84)):
            stare(f, "brass", "azure", "night", p["lids"], p["frown"], p["wide"], p["gaze"], p["crack"])
        # The lid on its hinge
        with f.frame(move(1.02, 0, 2.34), turn("y", p["cap"])):
            f.beam("brass", (0.02, -0.26, 0), (0.02, 0.26, 0), 0.13, 0.13)
            with f.frame(move(-1.04, 0, 0)):
                f.lathe("brass", [(0.03, 0.0), (0.98, 0.0), (1.02, 0.03), (1.02, 0.14), (0.9, 0.19), (0.4, 0.22), (0.03, 0.22)], 40)
                f.lathe("night", [(0.9, -0.012), (0.03, -0.012)][::-1], 36)
                f.lathe("gilt", [(0.05, 0.2), (0.12, 0.24), (0.16, 0.32), (0.1, 0.4), (0.03, 0.42)], 16)
        # The small telescope that finds the way for the large one
        for z in (0.42, 1.3):
            f.beam("brass", (0.8, 0, z), (1.14, 0, z), 0.09, 0.09)
        with f.frame(move(1.22, 0, 0)):
            f.lathe("tube2", [(0.03, 0.12), (0.1, 0.12), (0.1, 0.34), (0.15, 0.36), (0.15, 1.3), (0.2, 1.36), (0.2, 1.62), (0.14, 1.62)], 20)
            f.lathe("azure", [(0.17, 1.58), (0.03, 1.6)], 18)
    hips = [on(mount, -1.15, s * 0.3, z) for s, z in ((-1, 2.0), (-1, 0.05), (1, 2.0), (1, 0.05))]
    for i, (x, y) in enumerate(PAWS):
        way = unit(v(x - 0.9, y, 0))
        limb(f, ("cast", "brass"), hips[i], v(x, y, 0) + way * p["slide"][i] + v(0, 0, p["lift"][i]), 1.5, 1.95 if i % 2 == 0 else 1.8,
             (way[0] * (0.9 if i % 2 == 0 else 0.45), way[1] * 0.9, 1.0), 0.115)
    # It sees stars
    crown = on(barrel, 1.75, 0, 1.5)
    for i in range(STARS):
        a = (i / STARS + p["round"]) * TAU
        up = crown + SHEET[:3, 0] * 1.15 * math.cos(a) + SHEET[:3, 1] * (0.34 * math.sin(a) + 0.1) + SHEET[:3, 2] * (0.3 - 1.2 * math.sin(a))
        t = min(max(p["fallen"] * (STARS + 1) / 2 - i * 0.4, 0.0), 1.0)
        floor = v(-1.5 + 0.62 * i, -1.3 + 0.2 * (i % 3), 0.22)
        q = up + (floor - up) * t
        q[2] = up[2] + (floor[2] - up[2]) * t * t
        with f.frame(move(*q), SHEET, turn("z", 40 * i + 200 * t), turn("x", -35 * t), scale(max(p["stars"] * (0.24 + 0.05 * (i % 2)), 1e-4))):
            f.plate("glow", star(1.0), 0.25)
    nose = on(barrel, 0, 0, 2.5)
    flare(f, SHEET, nose - SHEET[:3, 2] * 1.4 + SHEET[:3, 0] * 0.62, p["flash"])
    places = dict(nose=(nose + SHEET[:3, 0] * 0.5 - SHEET[:3, 1] * 0.8, 0.5, 0.35, 25), joint=(on(third, 0.4, 0, 0), 0.3, 0.8, 55),
                  seat=(on(mount, -0.6, 0, 0.4), 0.5, 0.7, 50))
    steam(f, SHEET, TUBE_EDGE, places, "joint", p["puffs"], 3)
    return f


def tube_idle(i):
    """It looks for the right distance: the tubes slide a little out and in. The circle goes on tooth by tooth, and the lid nods."""
    t = i / 24
    s, c = math.sin(TAU * t), math.cos(TAU * t)
    blink = {13: 0.5, 14: 1.0, 15: 0.5}.get(i, 0.0)
    lift = [0.0] * 4
    if 2 < i < 9:
        lift[0] = 0.3 * math.sin(math.pi * (i - 2) / 7) ** 2
    return dict(out=0.3 + 0.06 * (1 - c), wheel=2 * t, tilt=19 + 1.0 * s, at=(0.03 * s, 0, 0.03 * math.sin(2 * TAU * t)),
                cap=112 + 5 * math.sin(2 * TAU * t), tail=4 * s,
                lids=(0.2 + 0.5 * blink, 0.05 + 0.3 * blink), gaze=(0.04 * s, 0.03 + 0.04 * s), lift=tuple(lift))


def tube_hit(i):
    """The lid claps shut, the head is driven back over its tubes, and there are stars."""
    if i in (0, 7):
        return tube_idle(0)
    return dict(
        ways(i, at={0: (0, 0, 0), 2: (0.24, 0.05, -0.16), 4: (-0.05, 0, 0.05), 7: (0, 0, 0)}, tilt={0: 19, 1: 29, 2: 32, 4: 13, 5: 16, 7: 19},
             look={0: 15, 2: 25, 5: 13, 7: 15}, lean={0: 0, 2: 8, 4: -4, 7: 0}, out={0: 0.3, 1: 0.06, 2: 0.0, 4: 0.44, 5: 0.4, 7: 0.3},
             cap={0: 112, 1: 6, 2: 0, 3: 25, 4: 128, 5: 118, 7: 112},
             lids={0: (0.2, 0.05), 1: (0.6, 0.3), 3: (0.6, 0.3), 5: (0.35, 0.1), 7: (0.2, 0.05)}, frown={0: 15, 2: -12, 5: -4, 7: 15},
             tail={0: 0, 2: 28, 4: -14, 7: 0}, wheel={0: 0, 2: -1.4, 7: -2},
             lift={0: (0, 0, 0, 0), 2: (0.5, 0, 0.3, 0), 4: (0, 0.1, 0, 0), 5: (0, 0, 0, 0), 7: (0, 0, 0, 0)}),
        stars={2: 0.6, 3: 1.0, 4: 1.0, 5: 0.9, 6: 0.5}.get(i, 0.0), round=i * 0.05,
    )


def tube_strike(i):
    """Tube into tube, down on its legs; then all of it at once, glass first."""
    if i in (0, 13):
        return tube_idle(0)
    return dict(
        ways(i, at={0: (0, 0, 0), 4: (0.12, 0, -0.3), 6: (0.17, 0, -0.34), 7: (-0.2, 0, 0.05), 9: (-0.12, 0, 0.0), 12: (0, 0, 0), 13: (0, 0, 0)},
             tilt={0: 19, 4: 13, 6: 12, 7: 3, 8: 3, 9: 6, 12: 19, 13: 19}, look={0: 15, 5: 20, 7: 3, 9: 6, 12: 15, 13: 15},
             out={0: 0.3, 4: 0.02, 6: 0.0, 7: 0.82, 8: 0.765, 9: 0.68, 11: 0.34, 12: 0.3, 13: 0.3},
             sag={0: (0, 0, 0), 6: (0, 0, 0), 7: (0, 0, 0), 8: (2, 2.5, 3), 9: (1, 1, 1), 10: (0, 0, 0), 13: (0, 0, 0)},
             cap={0: 112, 4: 64, 6: 52, 7: 158, 9: 140, 12: 112, 13: 112},
             lids={0: (0.2, 0.05), 4: (0.38, 0.2), 6: (0.42, 0.24), 7: (0.1, 0.02), 9: (0.14, 0.03), 12: (0.2, 0.05), 13: (0.2, 0.05)},
             frown={0: 15, 5: 24, 7: 18, 13: 15}, wide={0: 1, 6: 1.1, 7: 0.7, 9: 0.8, 12: 1, 13: 1}, tail={0: 0, 5: -18, 7: 34, 9: 16, 12: 0, 13: 0},
             wheel={0: 0, 6: -3, 7: 3, 12: 4, 13: 4}, lift={0: (0, 0, 0, 0), 5: (0, 0, 0, 0), 6: (0.25, 0, 0, 0), 7: (0, 0, 0, 0), 13: (0, 0, 0, 0)}),
        flash={7: 1.6, 8: 1.2}.get(i, 0.0), puffs=burst(i, 7, 5, ("joint", 0.4, 0.3), ("seat", 0.3, 0.9)),
    )


def tube_fall(i):
    """The glass is broken and it sees stars. The tubes run out of each other, the head comes down on the floor and pulls the mount after it, and
    the stars go out and drop, one after the other.
    """
    apart = (0.3, 0.45, 0.35, 0.3)
    return dict(
        ways(i, at={0: (0, 0, 0), 1: (0.14, 0, 0.05), 3: (0.12, 0, 0.0), 5: (-0.14, 0, -0.2), 7: (-0.05, 0, -0.75), 8: (-0.05, 0, -0.62),
                    10: (0.05, 0, -1.02), 11: (0.05, 0, -0.93), 12: (0.05, 0, -1.04), 15: (0.05, 0, -1.04)},
             tilt={0: 19, 1: 28, 2: 31, 4: 20, 7: -9, 8: -6, 10: 1, 12: 0, 15: 0}, look={0: 15, 2: 24, 7: 16, 15: 16},
             lean={0: 0, 2: 7, 5: -6, 10: -10, 15: -10}, out={0: 0.3, 1: 0.06, 3: 0.2, 5: 0.5, 7: 0.7, 8: 0.68, 10: 0.74, 15: 0.74},
             sag={0: (0, 0, 0), 3: (0, 0, 0), 5: (5, 6, 7), 7: (9, 9, 4), 8: (7, 7, 0), 10: (7, 6, -10), 12: (8, 6, -10), 15: (8, 6, -10)},
             cap={0: 112, 1: 0, 2: 10, 4: 118, 7: 96, 8: 150, 10: 100, 12: 70, 13: 78, 15: 74},
             lids={0: (0.2, 0.05), 1: (0.6, 0.3), 3: (0.12, 0.03), 7: (0.1, 0.03), 9: (0.3, 0.1), 12: (0.42, 0.14), 14: (0.66, 0.2),
                   15: (0.66, 0.2)}, frown={0: 15, 2: -10, 6: -20, 15: -12}, wide={0: 1, 3: 0.6, 8: 0.6, 12: 1, 15: 1},
                   crack={0: 0, 1: 0.5, 3: 0.9, 5: 1, 15: 1},
             tail={0: 0, 2: 26, 5: -10, 7: 40, 9: 0, 11: -26, 15: -26}, wheel={0: 0, 4: -2, 8: 3, 12: 4.4, 15: 4.4},
             lift={0: (0, 0, 0, 0), 2: (0.45, 0, 0.3, 0), 4: (0, 0, 0, 0), 7: (0, 0.35, 0, 0.35), 9: (0, 0, 0, 0), 15: (0, 0, 0, 0)},
             slide={0: (0,) * 4, 4: (0,) * 4, 7: (0.2, 0.1, 0.2, 0.1), 10: apart, 15: apart},
             fallen={0: 0, 9: 0, 14: 1, 15: 1}),
        stars=min(max((i - 1) / 2, 0.0), 1.0), round=i * 0.05, puffs=burst(i, 7, 5.5, ("nose", 0.42, 0.3), ("joint", 0.34, 0.8), ("seat", 0.4, 2.0)),
    )


FOES["lens_tube"] = dict(make=telescope, clips=dict(idle=tube_idle, hit=tube_hit, strike=tube_strike, fall=tube_fall), stuffs=TUBE_STUFF, **TUBE_VIEW)


# -- the globe -------------------------------------------------------------------------------------------------------
# A floor globe that is one large eye. It turns between a brass meridian and a wooden horizon on four bowed legs with claws; one strip of its paper
# has come loose and stands up like a forelock. It strikes by rolling out of its ring, and when it is beaten the sea runs out of it, with a ship on
# it.
PAD = [(-1.5, -1.35), (1.45, -1.4), (-1.5, 1.35), (1.5, 1.4)]
GLOBE = dict(
    at=(0.0, 0.0, 0.0), tilt=0.0, lean=0.0, look=15.0,
    swing=0.0,  # the meridian, tipped forward
    axis=(0.0, 0.0, 1.0), spin=0.0,  # the globe turned about this
    ball=(0.0, 0.0, 3.0), free=0.0,  # where it is when it has left its ring: 0 in the ring, 1 there
    lids=(0.22, 0.05), frown=14.0, wide=1.0, gaze=(0.0, 0.0),
    curl=0.0,  # the loose strip: 0 a forelock, 1 lying down
    lift=(0.0,) * 4, slide=(0.0,) * 4,
    dash=0.0, flash=0.0, crack=0.0,
    sea=0.0, ship=(0.0, 0.0, 0.0),  # the puddle, and in it a ship: across, how it rocks, its size
    puffs=(),
)
MIDDLE, EARTH, LOW = 3.02, 1.42, 0.62  # how high the globe hangs, how large it is, and how far under its middle the horizon lies
GLOBE_VIEW = dict(yaw=30, raised=8, room=(138, 12, 14))
GLOBE_EDGE = (-4.2, 2.8, 5.6)
GLOBE_STUFF = dict(SIGHT, sea=stuff((104, 176, 214), (16, 48, 84), 1.0, 0.25), sea2=stuff((62, 126, 184), (14, 40, 78), 1.0, 0.2),
                   land=stuff((250, 214, 130), (100, 58, 18), 1.0, 0.2), land2=stuff((168, 196, 108), (50, 66, 18), 1.0, 0.2),
                   land3=stuff((240, 150, 116), (112, 40, 22), 1.0, 0.2), chalk=stuff((255, 248, 232), (96, 76, 60), 0.7, 0.15),
                   walnut=stuff((168, 92, 62), (56, 22, 14), 1.0, 0.5))
# Lands as an old map has them: degrees east of the eye, and north
LANDS = [
    ("land", ((-38, 40), (-50, 52), (-66, 60), (-88, 62), (-112, 58), (-128, 46), (-118, 34), (-104, 26), (-96, 12), (-88, 24), (-78, 30), (-66, 32),
              (-54, 34), (-46, 32))),
    ("land2", ((-44, 22), (-58, 26), (-74, 22), (-84, 8), (-76, -4), (-74, -20), (-66, -36), (-58, -34), (-54, -16), (-46, -2), (-38, 8))),
    ("land3", ((-100, -14), (-114, -10), (-130, -16), (-134, -30), (-120, -38), (-104, -32))),
    ("land3", ((38, 48), (52, 60), (76, 64), (98, 56), (92, 40), (80, 26), (68, 14), (60, 20), (52, 30), (42, 36))),
    ("land", ((60, 4), (76, 10), (90, 0), (88, -16), (78, -34), (70, -52), (64, -40), (60, -18), (54, -6))),
    ("land2", ((136, 50), (156, 58), (176, 52), (172, 36), (154, 30), (140, 38))),
    ("land2", ((148, 6), (164, 12), (178, 0), (168, -16), (152, -12))),
    ("chalk", ((-20, -62), (-70, -66), (-120, -62), (-170, -68), (-170, -80), (-100, -84), (-20, -80))),
]


@functools.lru_cache(maxsize=None)
def coast(land):
    """A coast through these points, with bays and capes."""
    p = curve(land, 41, closed=True)[:-1]
    i = np.arange(40)
    rough = min(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() / 160, 1.2)
    return tuple(map(tuple, (p + rough * np.stack([1.3 * np.sin(i * 2.4) + np.sin(i * 1.1 + 2), 1.2 * np.cos(i * 2.9 + 1)], 1)).tolist()))


def on_earth(r):
    """Degrees east of the eye and north, on a ball with the eye toward -x."""
    def put(q):
        a, b = np.radians(q[:, 0]), np.radians(q[:, 1])
        return np.stack([-np.cos(a) * np.cos(b) * r, np.sin(a) * np.cos(b) * r, np.sin(b) * r], 1)
    return put


def bowed(f, hip, foot, out):
    """A leg as the cabinetmaker cuts it, bowed out at the knee and in at the ankle, with a claw on a ball. The lower the hip, the wider the knee."""
    down = max(hip[2] - foot[2], 0.1)
    knee = max(2.25 - down, 0) * 0.42
    path = curve([hip, hip + out * (0.24 + knee) + v(0, 0, -0.2 * down), hip * 0.42 + foot * 0.58 + out * (0.02 + knee * 0.6) + v(0, 0, 0.02 * down),
                  foot + out * (-0.2 + knee * 0.1) + v(0, 0, 0.14 * down + 0.2), foot + v(0, 0, 0.2)], 18)
    path[:, 2] = np.maximum(path[:, 2], 0.14)
    f.tube("walnut", path, [0.22, 0.27, 0.25, 0.19, 0.14, 0.11, 0.1, 0.12, 0.13], 16)
    f.ball("gilt", foot + v(0, 0, 0.19), 0.19, 16)
    side = np.cross(out, (0, 0, 1))
    for s in (-0.75, 0.0, 0.75):
        way = unit(out + side * s)
        f.tube("walnut", [foot + v(0, 0, 0.36), foot + way * 0.18 + v(0, 0, 0.32), foot + way * 0.25 + v(0, 0, 0.16),
                          foot + way * 0.23 + v(0, 0, 0.03)], [0.08, 0.08, 0.06, 0.03], 8)
    with f.frame(aim(hip + out * (0.24 + knee) + v(0, 0, -0.2 * down) + out * 0.24, out)):
        f.lathe("gilt", [(0.15, -0.04), (0.13, 0.03), (0.06, 0.07), (0.02, 0.08)], 14)


def globe(**pose):
    p = {**GLOBE, **pose}
    f = Foe()
    on = lambda m, *q: (m @ [*q, 1])[:3]
    stand = move(*p["at"]) @ move(0, 0, MIDDLE - LOW) @ turn("y", p["tilt"]) @ turn("x", p["lean"])
    with f.frame(stand):
        # The horizon
        f.lathe("walnut", [(1.72, -0.1), (2.08, -0.1), (2.2, -0.02), (2.2, 0.1), (2.12, 0.14), (1.72, 0.14), (1.72, -0.1)], 56)
        f.lathe("brass", [(1.7, 0.13), (1.86, 0.13), (1.86, 0.17), (1.7, 0.17), (1.7, 0.13)], 56)
        for i in range(24):
            a = (i + 0.5) / 24 * TAU
            f.beam("gilt" if i % 2 else "card", (2.2 * math.cos(a), 2.2 * math.sin(a), 0.0), (2.2 * math.cos(a), 2.2 * math.sin(a), 0.09),
                   0.2 if i % 2 else 0.07, 0.03, up=(math.cos(a), math.sin(a), 0))
        # Arms under the globe and the cup it runs in
        for i in range(4):
            c, s = math.cos((i + 0.5) * TAU / 4), math.sin((i + 0.5) * TAU / 4)
            f.tube("walnut", curve([(1.85 * c, 1.85 * s, -0.08), (1.45 * c, 1.45 * s, -0.62), (0.75 * c, 0.75 * s, -1.05),
                                    (0.1 * c, 0.1 * s, -1.14)], 10), [0.1, 0.09, 0.09, 0.12], 10)
        f.lathe("brass", [(0.03, -1.38), (0.08, -1.36), (0.13, -1.31), (0.07, -1.26), (0.26, -1.2), (0.34, -1.06), (0.3, -1.0), (0.03, -1.02)], 24)
        with f.frame(move(0, 0, LOW), turn("z", p["look"]), turn("y", -p["swing"]), turn("x", 16)):
            # The meridian, with the pins the globe turns on
            with f.frame(aim((0, 0, 0), (1, 0, 0))):
                f.lathe("brass", [(1.52, -0.07), (1.7, -0.07), (1.7, 0.07), (1.52, 0.07), (1.52, -0.07)], 64)
                for i in range(24):
                    a = i / 24 * TAU
                    f.beam("hole", (1.62 * math.cos(a), 1.62 * math.sin(a), -0.075), (1.7 * math.cos(a), 1.7 * math.sin(a), -0.075), 0.035, 0.01)
            f.lathe("gilt", [(0.05, 1.5), (0.12, 1.5), (0.12, 1.72), (0.26, 1.74), (0.26, 1.82), (0.12, 1.86), (0.08, 1.96), (0.16, 2.06),
                             (0.1, 2.2), (0.03, 2.24)], 22)
            f.lathe("gilt", [(0.03, -1.8), (0.12, -1.76), (0.12, -1.5), (0.03, -1.5)], 16)
    for i, (x, y) in enumerate(PAD):
        out = unit(v(x, y, 0))
        hip = on(stand, *(unit(v(x, y, 0)) * 1.92)[:2], -0.1)
        foot = v(x, y, 0) + out * p["slide"][i] + v(0, 0, p["lift"][i])
        bowed(f, hip, foot, unit(v(*(foot - hip)[:2], 0) + out * 0.6))
    # The globe
    home = on(stand, 0, 0, LOW)
    mid = home + (v(*p["ball"]) - home) * p["free"]
    own = 1 - p["free"]
    with f.frame(move(*mid), turn("z", p["look"]), turn("y", p["tilt"] * own), turn("x", 16)), f.spinning(p["axis"], p["spin"]):
        f.ball("sea", (0, 0, 0), EARTH, 56)
        put = on_earth(EARTH + 0.024)
        for mat, land in LANDS:
            skin(f, mat, coast(land), put, 2)
        for north, r in ((0, 0.022), (28, 0.014), (-28, 0.014)):
            b = math.radians(north)
            with f.frame(move(0, 0, EARTH * math.sin(b))):
                f.ring("gilt" if north == 0 else "sea2", EARTH * math.cos(b) + 0.004, r, segs=56, thin=6)
        # Where the loose strip was, the plaster shows
        skin(f, "chalk", [(-27, 86), (-34, 70), (-35, 52), (-28, 36), (-20, 24), (-13, 36), (-7, 52), (-9, 70)], on_earth(EARTH + 0.034), 2)
        north = v(-math.cos(math.radians(60)) * math.cos(math.radians(21)), -math.cos(math.radians(60)) * math.sin(math.radians(21)),
                  math.sin(math.radians(60))) * (EARTH + 0.05)
        fore = unit(v(-1, -0.38, 0))
        h = p["curl"]
        rise = [(-0.12, 0.02), (0.1, 0.2), (0.4, 0.84), (0.95, 1.2), (1.42, 0.98), (1.48, 0.56), (1.2, 0.44)]
        # Lying down it follows the globe
        lain = on_earth(EARTH)(np.column_stack([np.full(7, -21.0), np.linspace(66, 6, 7)])) * np.linspace(1.03, 1.075, 7)[:, None]
        lock = [(north + fore * x + v(0, 0, z)) * (1 - h) + q * h for (x, z), q in zip(rise, lain)]
        lock = curve(lock, 22)
        f.ribbon("chalk", lock, [0.32, 0.5, 0.6, 0.52, 0.4, 0.22, 0.05], 0.03, side=(0.38, -1, 0))
        f.ribbon("sea", lock, [0.26, 0.42, 0.5, 0.42, 0.3, 0.14, 0.02], 0.02, side=(0.38, -1, 0), lift=0.026)
        # The eye, on a compass rose
        up = math.radians(11)
        with f.frame(aim(v(-math.cos(up), 0, math.sin(up)) * EARTH * 0.94, (-math.cos(up), 0, math.sin(up)))):
            f.plate("gilt", star(1.14, 0.7, 8, 0.0), 0.05, 0.0)
            f.plate("garnet", star(1.0, 0.72, 8, 1 / 16), 0.05, 0.03)
            with f.frame(move(0, 0, 0.05), scale(0.64)):
                stare(f, "brass", "garnet", "walnut", p["lids"], p["frown"], p["wide"], p["gaze"], p["crack"])
    # What it leaves in the air when it rolls out
    d = p["dash"]
    for i, (y, z, long) in enumerate(((0.95, 0.75, 2.0), (-0.2, 1.36, 1.7), (-1.0, 0.8, 2.2), (-1.3, -0.1, 2.5), (-0.9, -0.95, 1.9))):
        a = mid + v(0.75, y * 0.95, z * 0.95)
        with f.frame(move(*(a if d > 0 else mid)), scale(1.0 if d > 0 else 1e-4)):
            f.tube("figure", [(0, 0, 0), (long * 0.3 * d, 0, 0.02), (long * d, 0, 0.06)], [0.01, 0.055 * d, 0.004], 6)
    nose = mid + SHEET[:3, 0] * -0.4
    flare(f, SHEET, nose - SHEET[:3, 2] * 1.7, p["flash"])
    # The sea, spilled, and a ship on it
    s = p["sea"]
    if s > 0:
        lake = v(-0.35, -0.35, 0.035)
    else:
        lake = v(0, 0, MIDDLE)
    with f.frame(move(*lake), scale(max(s, 1e-4), max(s, 1e-4), 1 if s > 0 else 1e-4), turn("z", -30)):
        shore = [(2.2 * (1 + 0.1 * math.sin(3 * q + 1) + 0.05 * math.sin(7 * q)) * math.cos(q),
                  1.0 * (1 + 0.12 * math.sin(2 * q) + 0.06 * math.sin(5 * q + 2)) * math.sin(q)) for q in np.arange(48) / 48 * TAU]
        f.plate("sea2", shore, 0.04)
        f.plate("sea", [(x * 0.86, y * 0.8) for x, y in shore], 0.04, 0.02)
    across, rock, size = p["ship"]
    dock = v(-0.35, -0.35, 0.05) + SHEET[:3, 0] * across + v(0.5, -0.86, 0) * 0.62
    with f.frame(move(*(dock if size > 0 else v(0, 0, MIDDLE))), SHEET, turn("z", rock), scale(max(size, 1e-4))):
        f.plate("walnut", [(-0.46, 0.2), (-0.34, 0.0), (0.3, 0.0), (0.46, 0.24), (0.3, 0.17), (-0.3, 0.15)], 0.2)
        f.rod("walnut", (0, 0.1, 0), (0, 1.0, 0), 0.03, segs=8)
        f.plate("figure", [(0.05, 0.26), (0.42, 0.3), (0.3, 0.6), (0.05, 0.92)], 0.03)
        f.plate("figure", [(-0.05, 0.26), (-0.38, 0.3), (-0.05, 0.8)], 0.03)
        f.plate("lake", [(0, 0.98), (-0.24, 1.05), (0, 1.12)], 0.03)
    places = dict(ring=(on(stand, -0.4, 0, 0.9), 0.2, 0.7, 60), floor=(v(0.9, -1.2, 0.4), 0.5, 0.35, 30))
    steam(f, SHEET, GLOBE_EDGE, places, "ring", p["puffs"], 2)
    return f


def globe_idle(i):
    """The great eye looks to one side and comes back; its forelock nods, and once it blinks."""
    t = i / 24
    s, c = math.sin(TAU * t), math.cos(TAU * t)
    blink = {10: 0.45, 11: 1.0, 12: 0.5}.get(i, 0.0)
    lift = [0.0] * 4
    if 15 < i < 22:
        lift[0] = 0.22 * math.sin(math.pi * (i - 15) / 7) ** 2
    return dict(spin=9 * s - 5 * (1 - c), curl=0.07 * math.sin(TAU * t + 0.6) - 0.07 * math.sin(0.6),
                lids=(0.22 + 0.45 * blink, 0.05 + 0.32 * blink), at=(0, 0, 0.025 * math.sin(2 * TAU * t)), lift=tuple(lift), swing=0.8 * s)


def globe_hit(i):
    """A box on the ear: it whirls once round in its ring while the stand rocks on its claws."""
    if i in (0, 7):
        return globe_idle(0)
    return ways(
        i, at={0: (0, 0, 0), 2: (-0.05, 0.04, -0.1), 4: (-0.06, 0, 0.04), 7: (0, 0, 0)}, tilt={0: 0, 1: 7, 2: 9, 4: -5, 5: -2, 7: 0},
        lean={0: 0, 2: 4, 4: -2, 7: 0}, spin={0: 0, 1: -70, 2: -165, 3: -250, 4: -320, 5: -362, 6: -368, 7: -360},
        lids={0: (0.22, 0.05), 1: (0.6, 0.3), 3: (0.05, 0.02), 5: (0.04, 0.02), 7: (0.22, 0.05)}, wide={0: 1, 2: 0.5, 5: 0.55, 7: 1},
        frown={0: 14, 2: -10, 5: -6, 7: 14}, curl={0: 0, 2: 0.35, 4: -0.15, 7: 0}, swing={0: 0, 2: -10, 4: 7, 7: 0},
        lift={0: (0, 0, 0, 0), 2: (0.4, 0, 0.4, 0), 4: (0, 0.15, 0, 0.15), 5: (0, 0, 0, 0), 7: (0, 0, 0, 0)},
    )


def globe_strike(i):
    """It rolls its eye up and leans back, and then the whole world comes out of its ring at one."""
    if i in (0, 13):
        return globe_idle(0)
    return dict(
        ways(i, at={0: (0, 0, 0), 4: (-0.1, 0, -0.3), 6: (-0.08, 0, -0.26), 7: (0.0, 0, 0.06), 9: (-0.03, 0, 0.0), 11: (0.05, 0, -0.1),
                    12: (0, 0, 0), 13: (0, 0, 0)}, tilt={0: 0, 4: 10, 5: 11, 7: -9, 9: -3, 11: 4, 12: 0.5, 13: 0},
                    look={0: 15, 7: 5, 9: 9, 12: 15, 13: 15},
             spin={0: 0, 4: 30, 5: 34, 6: -120, 7: -360, 8: -372, 10: -345, 12: -360, 13: -360},
             ball={0: (0, 0, 3), 5: (0.2, 0, 2.9), 6: (-1.35, -0.05, 3.35), 7: (-2.52, -0.1, 2.75), 8: (-2.42, -0.08, 2.95), 9: (-1.85, -0.05, 3.5),
                   10: (-1.05, 0, 3.6), 11: (-0.3, 0, 3.1), 12: (0, 0, 3.02), 13: (0, 0, 3.02)},
             free={0: 0, 5: 0, 6: 1, 10: 1, 11: 1, 12: 0, 13: 0},
             lids={0: (0.22, 0.05), 4: (0.36, 0.18), 6: (0.36, 0.18), 7: (0.2, 0.04), 13: (0.22, 0.05)},
             frown={0: 14, 5: 22, 7: 24, 9: 18, 12: 14, 13: 14}, swing={0: 0, 5: -9, 7: 16, 9: -8, 11: 4, 12: 0, 13: 0},
             curl={0: 0, 5: -0.1, 7: -0.1, 9: 0.2, 11: 0.1, 12: 0, 13: 0},
             lift={0: (0, 0, 0, 0), 5: (0.2, 0, 0.2, 0), 7: (0, 0.25, 0, 0.25), 8: (0, 0, 0, 0), 13: (0, 0, 0, 0)}),
        axis=(0, 1, 0), dash={6: 0.6, 7: 1.0, 8: 0.5}.get(i, 0.0), flash={7: 1.5, 8: 1.28}.get(i, 0.0), puffs=burst(i, 7, 5, ("ring", 0.42, 0.2)),
    )


def globe_fall(i):
    """The stand goes down on its knees and lets go of the globe. It rolls out before the hero, lies still, and the sea runs out of it. A ship sails
    on what is left.
    """
    wide = (-0.3, -0.5, 0.2, 0.0)
    return dict(
        ways(i, at={0: (0, 0, 0), 1: (-0.02, 0, 0.05), 3: (-0.05, 0.1, -0.2), 5: (-0.04, 0.3, -0.95), 7: (-0.12, 0.45, -1.42),
                    8: (-0.12, 0.45, -1.32), 9: (-0.12, 0.45, -1.38), 15: (-0.12, 0.45, -1.38)},
                    tilt={0: 0, 2: 11, 3: 9, 5: -14, 7: -6, 9: 5, 11: 2, 12: 4, 15: 4}, lean={0: 0, 2: 4, 5: -4, 7: 3, 9: -2, 11: 1, 15: 1},
             look={0: 15, 3: 15, 8: 22, 15: 24}, spin={0: 0, 1: 40, 3: 62, 4: 40, 6: -110, 8: -300, 10: -395, 11: -385, 13: -352, 15: -356},
             ball={0: (0, 0, 3), 3: (0.2, 0, 2.8), 5: (-0.75, 0, 2.6), 7: (-1.3, -0.1, 1.46), 8: (-1.5, -0.12, 1.72), 9: (-1.7, -0.15, 1.46),
                   11: (-1.6, -0.15, 1.46), 13: (-1.35, -0.15, 1.46), 15: (-1.38, -0.15, 1.46)},
             free={0: 0, 3: 0, 5: 1, 15: 1}, swing={0: 0, 2: -14, 5: 18, 7: -20, 10: -34, 12: -31, 15: -31},
             crack={0: 0, 1: 0.5, 3: 0.85, 5: 1, 15: 1}, lids={0: (0.22, 0.05), 1: (0.6, 0.3), 3: (0.06, 0.02), 9: (0.1, 0.03), 11: (0.35, 0.1),
                 13: (0.44, 0.16), 14: (0.66, 0.2), 15: (0.66, 0.2)},
             frown={0: 14, 2: -8, 6: -20, 15: -10}, wide={0: 1, 2: 0.55, 9: 0.6, 13: 1, 15: 1}, curl={0: 0, 2: 0.3, 4: 0.3, 5: 0.9, 6: 1, 15: 1},
             lift={0: (0, 0, 0, 0), 2: (0.35, 0, 0.35, 0), 4: (0, 0, 0, 0), 15: (0, 0, 0, 0)}, slide={0: (0,) * 4, 3: (0,) * 4, 7: wide, 15: wide},
             sea={0: 0, 7: 0, 8: 0.3, 11: 0.82, 14: 1, 15: 1},
             ship={0: (0.0, 0, 0), 9: (0.0, 0, 0), 11: (0.25, 14, 0.8), 12: (0.5, -9, 1.05), 13: (0.7, 6, 1.05), 14: (0.85, -3, 1.05),
                   15: (0.92, 2, 1.05)}),
        axis=(0, 1, 0), puffs=burst(i, 7, 5.5, ("floor", 0.42, 0.2), ("ring", 0.36, 1.0)),
    )


FOES["lens_globe"] = dict(make=globe, clips=dict(idle=globe_idle, hit=globe_hit, strike=globe_strike, fall=globe_fall), stuffs=GLOBE_STUFF,
                          **GLOBE_VIEW)
