"""The lighthouse lens from the shop in Shutterglass Exchange, let out of its lantern. It hangs low between six high knees, like dividers walking
over a chart, and its bull's-eye never leaves the hero: rings of glass that turn against each other around a lamp behind an iris.
"""

from __future__ import annotations

import math

import numpy as np

from bestiary import turned
from kit import TAU, Foe, aim, curve, move, scale, turn, unit, v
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
    # Cracks run out from one blow, and pieces are missing where they meet
    hurt = v(0.38, -0.52)
    ends = [(1.06 * math.cos(a), 1.06 * math.sin(a)) for a in np.radians([-6, 38, 100, 160, 215, 262, 305])]
    for end in ends:
        at = [hurt + (v(*end) - hurt) * t + v(-(end[1] - hurt[1]), end[0] - hurt[0]) * q for t, q in ((0, 0), (0.24, 0.09), (0.45, -0.06), (0.72, 0.07), (1.0, 0.0))]
        for i, (a, b) in enumerate(zip(at, at[1:])):
            b = a + (b - a) * min(max(p["crack"] * 4 - i, 0.02), 1.0)
            high = max(surface(np.linalg.norm(a)), surface(np.linalg.norm(b))) + 0.02
            with f.frame(move(*a, high), shown(p["crack"] * 4 > i)):
                f.beam("hole", (0, 0, 0), (*(b - a), 0), 0.05 if i < 2 else 0.035, 0.03)
    for x, y, r, a in ((0.42, -0.6, 0.27, 10), (0.88, -0.2, 0.19, 60), (-0.1, -0.88, 0.17, 130), (-0.75, 0.42, 0.2, 30)):
        with f.frame(move(x, y, surface(math.hypot(x, y)) + 0.015), turn("z", a), scale(max(min(p["crack"] * 3 - 1, 1.0), 1e-4))):
            f.plate("hole", [(r, 0.1 * r), (0.2 * r, 0.75 * r), (-0.9 * r, 0.3 * r), (-0.5 * r, -0.6 * r), (0.35 * r, -0.8 * r)], 0.02)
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
    return ways(
        i, at={0: (0, 0, 0), 2: (0.52, 0.1, -0.3), 4: (0.05, 0, 0.12), 5: (-0.12, 0, 0.05), 7: (0, 0, 0)}, tilt={0: 6, 1: 24, 2: 27, 4: 0, 5: -2, 7: 6}, look={0: 14, 2: 30, 5: 10, 7: 14}, lean={0: 0, 2: 9, 4: -5, 5: -3, 7: 0},
        iris={0: 0.62, 1: 0.05, 3: 0.0, 5: 0.45, 7: 0.62}, spin={0: 0, 2: -0.5, 4: -0.85, 7: -1.0}, lift={0: STILL, 2: (0.2, 0, 0, 0.75, 0.3, 0), 4: (0, 0.2, 0, 0, 0, 0), 5: STILL, 7: STILL},
    )


def strike(i):
    """Light runs together in the glass, the iris closes over it, and then all of it falls on one point, as under a burning glass."""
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
