"""The yarn winder, awake: a turned doll on the point of her spindle. Her skirt is the six-armed swift, with hanks of yarn over its pegs for flounces,
and it turns while she stands still. She holds the bobbin that is being filled over her head, and more bobbins hang from the arms on their threads.
Her hat is a hand spindle, with its polished whorl for a brim.

She is built as the viewer sees her, not along -x: x is to the right, the hero is at -x, and -y is toward the viewer. `sixfold` makes one limb six
times over; the runaway wheel is made with it too. What can be exchanged are functions: `dancer(SKIRT, CHARGE, **pose)`, the skirt and what hangs
from it on threads.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from clock import at, bent, turned
from kit import TAU, Foe, aim, curve, move, scale, stuff, turn, unit, v
from still import play
from wraith import strand

VIEW = dict(yaw=0, raised=10)

THIGH, SHIN, FOOT = 1.3, 1.16, 0.6
UPPER, FORE = 1.02, 1.02
RIB, HUB = 1.52, 0.3  # how long an arm of the swift is, and how far from the middle it is hinged
HEAP = ((0.35, 0.25, 0.8, 100.0), (0.1, 0.1, 1.35, 160.0))  # where the hanks of both tiers end up: x, y, how wide, and turned
TIERS = ((0.52, 0.12, 0.22, "yarn2"), (0.985, 0.15, 0.34, "yarn3"))  # where on the arm, how thick, how far it sags

REST = dict(
    at=(0.0, 0.0),  # the point she stands on: to the right, and up
    lean=(0.0, 0.0),  # degrees about that point: toward the hero, and toward the viewer
    hip=3.02,  # how high the hips are over the point
    knee=(0.35, -1.0, 0.0),  # where the knee of the standing leg gives
    turned=38.0,  # degrees that she has turned from the viewer to the hero
    bow=0.0,  # degrees forward from the waist
    side=0.0,  # and toward her right
    head=(-12.0, 8.0, 5.0),  # turned further to the hero, nodding, tilted
    free=(-0.03, -0.16, -2.0),  # the toe of the working leg, from the hips: to the right, away, up
    out=(-1.0, -0.12, 0.0),  # where its knee goes
    left=(0.25, -0.12, 2.66),  # hands, as the waist sees them
    right=(-0.25, -0.12, 2.66),
    elbows=(0.0, 0.1),  # how far they are let down, and forward
    spin=0.0,  # degrees of the skirt
    droop=23.0,  # how far its arms hang
    tip=(0.0, 0.0),  # the skirt out of level: degrees, and toward which side of the sheet (0 right, 90 away)
    long=0.42,  # thread that has run off the bobbins
    fling=0.0,  # 0 they hang, 1 they stand out level
    trail=0.0,  # degrees that they stay behind
    streak=0.0,  # degrees of the trace that the flying bobbins leave
    swing=(0.0, 0.0),  # the bobbins thrown to the right and away, where 1 is half way to level
    slip=(0, 0.0),  # a hank of the hem that comes off its peg: which one, and how far it hangs down
    shed=(0.0, 0.0),  # the upper and the lower hanks on their way from the skirt to the floor
    lost=(0.0, 0.0, 0.0, 0.0),  # the bobbin over her head out of her hands: 0..1, and where it is
    held=0.0,  # 1 it is in her left hand alone
    hat=0.0,  # the hat on its way from her head to her knee
    lids=1.0,  # 1 shut
    leaves=196.0,  # where on the skirt the yarn comes off that she winds: 180 is toward the hero, 270 toward the viewer
    reel=0.0,  # degrees of the bobbin over her head
)


def sixfold(f, m, deg, limb, n=6):
    """One limb `n` times around z of the frame `m`, turned by `deg`. After a turn by one of them the picture is the same as before."""
    for k in range(n):
        with f.frame(m), f.passing(turn("z", deg + k * 360.0 / n)):
            limb(k)


# ---------------------------------------------------------------------------------------------------------------------
# The skirt
# ---------------------------------------------------------------------------------------------------------------------
def rib_at(p, k):
    """How far arm `k` of the swift hangs. A skirt out of level hangs lower on one side."""
    a = p["spin"] + 60.0 * k
    much, side = p["tip"]
    return p["droop"] - much * math.cos(math.radians(a - side))


def on_rib(p, k, s, up=0.0):
    """A point of arm `k`, as the hub sees it: `s` is the part of the way out and `up` the height above it."""
    d = math.radians(rib_at(p, k))
    r, z = HUB + RIB * s * math.cos(d) + up * math.sin(d), -RIB * s * math.sin(d) + up * math.cos(d)
    a = math.radians(p["spin"] + 60.0 * k)
    return v(r * math.cos(a), r * math.sin(a), z)


def swag(p, k, s, sag, n=22):
    """The way of a hank from arm `k` to the next: it lies over both pegs and hangs a little between them."""
    a, b = on_rib(p, k, s, 0.09), on_rib(p, k + 1, s, 0.09)
    u = np.linspace(0, 1, n)[:, None]
    c = a + (b - a) * u
    # It keeps some of its roundness, and a skirt that spins throws it outward
    out = unit((a + b) * v(1, 1, 0))
    belly = 4 * u * (1 - u)
    level = p["fling"]
    return c + out * belly * sag * (0.55 + 0.35 * level) - v(0, 0, 1) * belly * sag * (1 - 0.8 * level)


def heaped(p, k, tier, n=22):
    """Where the same hank lies when it has fallen: part of a loose ring on the floor, as the sheet sees it."""
    a = math.radians(HEAP[tier][3] + 60.0 * k) + np.linspace(0, TAU / 6, n)
    x, y, r, _ = HEAP[tier]
    r = r * (1 + 0.13 * np.sin(3 * a + 2 * tier) + 0.07 * np.sin(5 * a + 1))
    return np.stack([x + r * np.cos(a), y + 0.75 * r * np.sin(a), 0.13 + 0.1 * tier + 0.09 * np.sin(4 * a + tier) ** 2], 1)


def loosened(p, k, tier, w, hub):
    """The way `w` of a hank as the sheet sees it, once it slips off its peg or falls to the floor."""
    w = w @ hub[:3, :3].T + hub[:3, 3]
    which, far = p["slip"]
    if tier == 1 and far and k in (which, (which - 1) % 6):
        u = np.linspace(0, 1, len(w)) if k != which else np.linspace(1, 0, len(w))
        w = w - np.outer(u ** 1.6, v(0.12, 0.1, 0.62)) * far
    t = p["shed"][tier]
    if t > 0:
        there = heaped(p, k, tier, len(w))
        s = min(1.0, t)
        # Down as things fall, and wider at once
        w = np.column_stack([w[:, :2] + (there[:, :2] - w[:, :2]) * (s * (2 - s)), w[:, 2] + (there[:, 2] - w[:, 2]) * s ** 1.7])
    return w

def swift(f, p, hub):
    """Six arms hinged to the hub like the ribs of an umbrella, and three tiers of hanks."""
    def rib(k):
        with f.frame(move(HUB, 0, 0), turn("y", rib_at(p, k))):
            turned(f, "box", v(-0.06, 0, 0), v(RIB + 0.1, 0, 0), [(0.045, 0), (0.05, 0.05), (0.075, 0.1), (0.05, 0.16), (0.062, 0.5), (0.045, 0.86),
                                                                  (0.07, 0.9),
                                                                  (0.07, 0.95), (0.04, 0.97), (0.03, 1)], 14)
            f.rod("brass", (0, -0.085, 0), (0, 0.085, 0), 0.075, segs=14)
            for (s, *_), high in zip(TIERS, (0.22, 0.3)):
                turned(f, "box", v(RIB * s, 0, 0), v(RIB * s, 0, high), [(0.035, 0), (0.03, 0.72), (0.055, 0.78), (0.06, 0.88), (0.02, 1)], 10)

    sixfold(f, hub, p["spin"], rib)

    def flounce(k):
        back = np.linalg.inv(hub @ turn("z", p["spin"] + 60.0 * k))
        for tier, (s, r, sag, mat) in enumerate(TIERS):
            w = loosened(p, k, tier, swag(p, k, s, sag), hub) @ back[:3, :3].T + back[:3, 3]
            u = np.linspace(0, 1, len(w))
            strand(f, mat, w, r * (0.62 + 0.38 * np.sin(np.pi * u) ** 0.6), 0.8, 6, 0.13, u * 0.9, 36)

    sixfold(f, hub, p["spin"], flounce)
    # What drives it: a crown wheel for a belt
    with f.frame(hub):
        f.lathe("brass", [(0.05, -0.1), (0.24, -0.1), (0.3, -0.06), (0.3, 0.05), (0.05, 0.05)], 28)
        with f.turning("z", p["spin"]), f.frame(move(0, 0, 0.12)):
            f.gear("brass", 0.37, 0.09, teeth=24, spokes=0, tooth=0.13)


# ---------------------------------------------------------------------------------------------------------------------
# Bobbins
# ---------------------------------------------------------------------------------------------------------------------
def bobbin(f, mat, r=0.17, long=0.44):
    """A wooden bobbin along z around the origin, wound with yarn."""
    h = long / 2
    for s in (-1, 1):
        a, b = sorted((s * h, s * (h - 0.07)))
        f.lathe("box", [(0.02, a), (r * 1.1, a), (r * 1.18, (a + b) / 2), (r * 1.1, b), (0.02, b)], 22, crease=60)
    z = np.linspace(-h + 0.07, h - 0.07, 13)
    f.lathe(mat, [(0.03, z[0]), *((r * (0.86 + 0.1 * math.sin(math.pi * i / 12)) - 0.02 * (i % 2), q) for i, q in enumerate(z)), (0.03, z[-1])], 24,
            crease=50)


def hung(f, p, hub, charge):
    """The bobbins on their threads. They hang from the ends of the arms, or stand out when she spins."""
    for k in range(6):
        end = at(hub, *on_rib(p, k, 1.0, -0.02))
        a = math.radians(p["spin"] + 60.0 * k)
        trail = math.radians(p["trail"])
        out = v(math.cos(a - trail), math.sin(a - trail), 0)
        q = p["fling"] * math.pi / 2
        d = hub[:3, :3] @ out * math.sin(q) - v(0, 0, 1) * math.cos(q)
        d = unit(d + v(*p["swing"], 0) * math.cos(q))
        long = p["long"]
        # Where the floor is in the way they lie down on it
        room = (end[2] - 0.21) / (long + 0.27)
        if -d[2] > room:
            c = max(min(room, 1.0), -0.2)
            flat = unit(d * v(1, 1, 0) + v(math.cos(1.9 * k), 0.8 * math.sin(1.9 * k), 0) * 0.2)
            d = flat * math.sqrt(1 - c * c) - v(0, 0, c)
        with f.passing(aim(end + d * long, -d, up=v(math.cos(a), math.sin(a), 0.01))):
            f.rod("thread", (0, 0, 0), (0, 0, long), 0.022, segs=8)
            f.lathe("brass", [(0.01, -0.06), (0.05, -0.05), (0.04, 0.0), (0.01, 0.02)], 10)
            with f.frame(move(0, 0, -0.27)):
                charge(f)
        # The trace it leaves in the air
        far = np.linalg.norm((end + d * (long + 0.27) - hub[:3, 3]) @ hub[:3, :3])
        t = np.radians(np.linspace(3, 3 + max(p["streak"], 0.01), 14))
        shown = p["streak"] > 18
        with f.named("streak"), f.passing(hub @ turn("z", p["spin"] + 60.0 * k - p["trail"])):
            z = (hub[:3, :3].T @ (end + d * (long + 0.27) - hub[:3, 3]))[2]
            f.tube("trace", np.stack([far * np.cos(-t), far * np.sin(-t), 0 * t + z], 1) if shown else np.outer(np.linspace(0, 1e-3, 14), v(1, 0, 0)),
                   0.09 * np.linspace(1, 0.0, 14) ** 0.8 * min(1.0, p["streak"] / 25) + 0.004 if shown else 1e-4, 10)


def drawn(f, p, hub, to):
    """The yarn on its way from the skirt up to the bobbin. It leaves the hem on the hero's side, wherever the hem is there just now."""
    s, _, sag, _ = TIERS[-1]
    hem = np.vstack([loosened(p, k, 1, swag(p, k, s, sag), hub) for k in range(6)])
    middle = hem.mean(0)
    a = np.degrees(np.arctan2(hem[:, 1] - middle[1], hem[:, 0] - middle[0])) % 360
    i = np.argsort(a)
    q = v(*(float(np.interp(p["leaves"], a[i], hem[i, j], period=360)) for j in range(3)))
    way = np.linspace(0, 1, 14)[:, None]
    line = q + (to - q) * way
    slack = p["lost"][0]
    if slack:
        line = line + np.sin(way * 11) ** 2 * v(0.0, 0.3, 0) * slack - np.sin(way * math.pi) * v(0, 0, 0.8) * slack
        line[:, 2] = np.maximum(line[:, 2], 0.04)
    f.tube("yarnline", line, 0.026, 8)


def small(f):
    bobbin(f, "yarn4")


# ---------------------------------------------------------------------------------------------------------------------
# The doll
# ---------------------------------------------------------------------------------------------------------------------
def leg(f, hip, toe, way, foot_way):
    """A turned leg. `foot_way` is where the foot points, up to the ankle from the toe."""
    ankle = toe + unit(foot_way) * FOOT
    knee, ankle1 = bent(hip, ankle, THIGH, SHIN, way)
    toe = toe + ankle1 - ankle
    ankle = ankle1
    f.ball("box", hip, 0.17, 18)
    turned(f, "box", hip, knee, [(0.13, 0), (0.17, 0.12), (0.165, 0.35), (0.11, 0.8), (0.09, 0.92), (0.1, 1)], 20)
    f.ball("brass", knee, 0.115, 18)
    turned(f, "box", knee, ankle, [(0.09, 0), (0.095, 0.08), (0.135, 0.3), (0.12, 0.5), (0.07, 0.86), (0.065, 1)], 20)
    # The shoe, and the steel point that a spindle runs on
    turned(f, "satin", ankle, toe, [(0.07, 0), (0.1, 0.1), (0.125, 0.3), (0.11, 0.55), (0.075, 0.76), (0.06, 0.8), (0.02, 0.81)], 20, crease=60)
    turned(f, "steel", ankle + (toe - ankle) * 0.78, toe, [(0.055, 0), (0.05, 0.3), (0.012, 1)], 14)
    # Its ribbons go crosswise up the ankle
    with f.frame(aim(ankle, knee - ankle, up=(0, 1, 0))):
        for s in (-1, 1):
            t = np.linspace(0, 1, 26)
            r = np.interp(t, [0, 1], [0.078, 0.118])
            f.tube("satin", np.stack([np.cos(s * t * TAU * 1.5 + 1.2) * r, np.sin(s * t * TAU * 1.5 + 1.2) * r, 0.02 + t * 0.44], 1), 0.026, 8)
    return knee


def hand(f, wrist, way, palm):
    """A mitten of wood, with a thumb. `palm` is where its inside looks."""
    with f.frame(aim(wrist, way, up=palm)):  # z out along the fingers, x out of the palm
        f.tube("box", curve([(0, 0, -0.02), (-0.015, 0, 0.12), (0.05, 0, 0.27)], 10), [0.055, 0.08, 0.03], 14, flat=0.6, up=(1, 0, 0))
        f.tube("box", curve([(0.02, -0.05, 0.05), (0.08, -0.07, 0.12), (0.1, -0.05, 0.18)], 8), [0.035, 0.022], 10)


def arm(f, shoulder, wrist, way, palm):
    elbow, wrist = bent(shoulder, wrist, UPPER, FORE, way)
    f.ball("brass", shoulder, 0.125, 18)
    turned(f, "box", shoulder, elbow, [(0.09, 0), (0.115, 0.15), (0.105, 0.4), (0.07, 0.9), (0.075, 1)], 18)
    f.ball("brass", elbow, 0.09, 16)
    turned(f, "box", elbow, wrist, [(0.07, 0), (0.09, 0.22), (0.075, 0.55), (0.05, 0.9), (0.055, 1)], 18)
    hand(f, wrist, wrist - elbow, palm)
    return wrist


def bodice(f):
    """From the waist up, along z: a turned baluster, laced like a corset."""
    line = [(0.2, 0.0), (0.15, 0.08), (0.135, 0.18), (0.15, 0.32), (0.21, 0.52), (0.29, 0.74), (0.32, 0.9), (0.3, 1.02)]
    f.lathe("bodice", [(0.03, 0.0), *line, (0.03, 1.02)], 30, crease=50)
    f.lathe("box", [(0.29, 1.0), (0.26, 1.09), (0.14, 1.17), (0.09, 1.24), (0.085, 1.4), (0.03, 1.4)], 28, crease=60)
    f.lathe("brass", [(0.29, 0.99), (0.325, 1.0), (0.325, 1.05), (0.28, 1.06)], 30)
    rad = lambda z: float(np.interp(z, [q[1] for q in line], [q[0] for q in line])) + 0.012
    for i in range(5):
        z0, z1 = 0.22 + 0.14 * i, 0.36 + 0.14 * i
        for s in (-1, 1):
            t = np.linspace(-1, 1, 7)
            a = s * t * (0.32 - 0.02 * i)
            z = z0 + (z1 - z0) * (t + 1) / 2
            r = np.array([rad(q) for q in z])
            f.tube("thread", np.stack([np.sin(a) * r, -np.cos(a) * r, z], 1), 0.02, 6)


def face(f, p):
    """A turned egg that looks along -y, painted like a penny doll. She dances with her eyes shut."""
    rx, ry, rz = 0.31, 0.32, 0.38
    f.ball("skin", (0, 0, 0), (rx, ry, rz), 30)

    def on(a, b, lift=1.0):
        """A place on the face: degrees to her left, and up."""
        a, b = math.radians(a), math.radians(b)
        return v(rx * math.sin(a) * math.cos(b), -ry * math.cos(a) * math.cos(b), rz * math.sin(b)) * lift

    # Hair, painted on as dolls have it, with a parting
    for s in (-1, 1):
        with f.frame(turn("z", s * 21), turn("x", -9)):
            f.ball("hair", (0, 0.066, 0.045), (rx * 1.06, ry * 1.0, rz * 1.0), 30)
    shut = min(max(p["lids"], 0.0), 1.0)
    for s in (-1, 1):
        # The lashes: a bow that hangs when the eye is shut, and stands over it when it is open
        bow = 9.0 * shut - 10.0 * (1 - shut)
        base = 2.0 + 9.0 * (1 - shut)
        t = np.linspace(-1, 1, 11)
        line = [on(s * 26 + 15 * q, base - bow * (1 - q * q), 1.03) for q in t]
        f.tube("lash", line, 0.022 * np.sqrt(np.maximum(1 - (t * 0.75) ** 2, 0.1)), 8)
        c = on(s * 27, 3, 1.0)
        with f.frame(aim(c, c * v(1, 1, 0.8), up=(0, 0, 1)), scale(max(1 - shut, 1e-4), 1 if shut < 1 else 1e-4, 1 if shut < 1 else 1e-4)):
            f.lathe("lash", [(0.07, -0.02), (0.065, 0.015), (0.01, 0.025)], 18, crease=80)
            with f.frame(move(0.026, 0.02, 0.02)):
                f.lathe("glint", [(0.02, 0.0), (0.018, 0.012), (0.005, 0.014)], 10, crease=80)
        c = on(s * 42, -19, 0.985)
        with f.frame(aim(c, c, up=(0, 0, 1))):
            f.lathe("cheek", [(0.075, -0.01), (0.065, 0.012), (0.01, 0.016)], 18, crease=80)
    c = on(0, -27, 0.99)
    with f.frame(aim(c, c, up=(0, 0, 1))):
        f.lathe("satin", [(0.045, -0.01), (0.036, 0.018), (0.01, 0.022)], 14, crease=80)


def spindle(f):
    """Her hat: whorl, cop and the hook at the upper end of a hand spindle. Along z."""
    f.lathe("whorl", [(0.05, -0.05), (0.33, -0.05), (0.385, -0.01), (0.385, 0.02), (0.3, 0.06), (0.05, 0.07)], 34, crease=60)
    z = np.linspace(0.06, 0.42, 13)
    r = np.interp(z, [0.06, 0.14, 0.24, 0.34, 0.42], [0.17, 0.235, 0.2, 0.12, 0.05])
    f.lathe("yarn3", [(0.03, 0.05), *((a - 0.018 * (i % 2), b) for i, (a, b) in enumerate(zip(r, z))), (0.03, 0.43)], 26, crease=50)
    turned(f, "steel", v(0, 0, 0.4), v(0, 0, 0.54), [(0.032, 0), (0.026, 0.8), (0.03, 1)], 10)
    f.tube("steel", curve([(0, 0, 0.52), (0.045, 0, 0.58), (0.01, 0, 0.64), (-0.04, 0, 0.59)], 12), 0.022, 8)


def stands(p):
    """The frames of the point she stands on, of her hips and of her waist."""
    x, z = p["at"]
    base = move(x, 0, z) @ turn("y", -p["lean"][0]) @ turn("x", p["lean"][1])
    facing = turn("z", -p["turned"])
    return base, base @ move(0, 0, p["hip"]) @ facing, base @ move(0, 0, p["hip"] + 0.5) @ facing @ turn("x", p["bow"]) @ turn("y", -p["side"])


def reaching(p, **hands):
    """The pose with its hands at places of the sheet."""
    back = np.linalg.inv(stands({**START, **p})[2])
    return {**p, **{k: tuple(at(back, *q)) for k, q in hands.items()}}


def dancer(skirt, charge, **pose):
    p = {**REST, **pose}
    f = Foe()
    base, hips, waist = stands(p)
    # Legs
    down = base[:3, 2]
    leg(f, at(hips, 0.13, 0, 0), at(base, 0, 0, 0), hips[:3, :3] @ v(*p["knee"]), down)
    level = base @ move(0, 0, p["hip"])
    toe = at(level, *p["free"])
    hip = at(hips, -0.13, 0, 0)
    way = base[:3, :3] @ v(*p["out"])
    knee, _ = bent(hip, toe + unit(hip + way - toe) * FOOT, THIGH, SHIN, way)
    knee = leg(f, hip, toe, way, knee - toe)
    with f.frame(hips):
        f.ball("bodice", (0, 0, 0.13), (0.27, 0.22, 0.2), 24)
    # Skirt
    hub = base @ move(0, 0, p["hip"] + 0.34)
    skirt(f, p, hub)
    hung(f, p, hub, charge)
    # Trunk
    with f.frame(waist):
        bodice(f)
    turn_, nod, tilt = p["head"]
    head = waist @ move(0, -0.03, 1.36) @ turn("z", -turn_) @ turn("x", nod) @ turn("y", tilt) @ move(0, 0, 0.34) @ scale(1.3)
    with f.frame(head):
        face(f, p)
    on = head @ move(0.02, 0.05, 0.3) @ turn("x", -10) @ turn("y", 5)
    off = p["hat"]
    if off > 0:
        # It turns over in the air once and comes down on her knee
        there = knee + v(0.0, 0, 0.12)
        q = on[:3, 3] + (there - on[:3, 3]) * off + v(0, 0, 9.0) * off * (1 - off)
        on = move(*q) @ turn("y", -90 - 278 * off) @ scale(1.3)
    with f.frame(on):
        spindle(f)
    # Arms, and the bobbin that they hold between them
    ends = []
    for s, name in ((1, "left"), (-1, "right")):
        low, fore = p["elbows"]
        w = arm(f, at(waist, s * 0.33, 0, 0.98), at(waist, *p[name]), waist[:3, :3] @ v(s, -fore, -low), waist[:3, :3] @ v(-s, 0, 0.6))
        ends.append(w)
    a, b = ends
    middle = (a + b) / 2 + waist[:3, 2] * 0.2
    middle = middle + (a + waist[:3, 2] * 0.24 - middle) * p["held"]
    gone, *there = p["lost"]
    middle = middle + (v(*there) - middle) * gone
    with f.frame(aim(middle, waist[:3, 0] * (1 - gone) + v(0.5, 0.85, 0) * gone, up=(0, 0, 1))), f.spinning("z", p["reel"]):
        bobbin(f, "yarn1", 0.2, 0.46)
        f.rod("steel", (0, 0, -0.34), (0, 0, 0.34), 0.035, segs=10)
    drawn(f, p, hub, middle + v(-0.17, -0.02, -0.04))
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How she moves
# ---------------------------------------------------------------------------------------------------------------------
def idle(i):
    """The skirt goes on by one arm out of six, and the bobbin fills. She stands on her point without a stir, but for her head,
    which nods to the music."""
    w = i / 24 * TAU
    late = math.sin(w - 0.9)
    return dict(
        spin=8 + i * 60 / 24, reel=i * 15.0, fling=0.05, trail=4.0,
        head=(REST["head"][0], REST["head"][1] + 1.5 * math.sin(w - 1.4), REST["head"][2] + 3.0 * late),
    )


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    """Frame `i` on the way through `poses`, each a frame number and what differs then from the start."""
    return {**START, **play(i, START, poses, **fixed)}


def hit(i):
    """She is pushed out of the pirouette, her eyes fly open and a hank slips; a wobble back, and she has it again."""
    back = dict(lean=(-12.5, 3.0), hip=2.92, leaves=290.0, turned=20.0, bow=-10.0, side=-10.0, head=(8.0, -14.0, -14.0), free=(-0.9, -0.2, -1.75),
                left=(0.95, -0.4, 2.0), right=(-1.35, -0.3, 2.1), held=1.0, tip=(15.0, 0.0), swing=(-1.0, -0.2), lids=0.0, slip=(4, 0.8), droop=18.0)
    over = dict(lean=(-8.0, 2.0), hip=2.8, leaves=300.0, turned=28.0, bow=-4.0, side=-4.0, head=(0.0, -4.0, -8.0), free=(-1.0, -0.2, -1.7),
                left=(1.3, -0.4, 1.7), right=(-1.4, -0.3, 1.6), held=1.0, tip=(-9.0, 0.0), swing=(0.5, 0.1), lids=0.0, slip=(4, 1.0), droop=30.0)
    fore = dict(lean=(5.0, 0.0), leaves=225.0, turned=42.0, bow=5.0, side=3.0, free=(-0.4, -0.2, -1.95), left=(0.7, -0.3, 2.35),
                right=(-0.7, -0.3, 2.3), held=0.6, tip=(5.0, 0.0), swing=(-0.3, 0.0), lids=0.5, slip=(4, 0.5))
    return act(i, [(0, {}), (1, back), (3, over), (5, fore), (7, dict(slip=(4, 0.0)))], spin=8 + (0, 16, 30, 40, 47, 52, 57, 60)[i],
               reel=(0, 40, 90, 150, 210, 270, 320, 360)[i])


def strike(i):
    """She winds herself up in the fourth position, spins until the bobbins stand out level and go through the hero, and curtsies."""
    wind = dict(at=(0.1, 0.0), leaves=330.0, lean=(-5.0, 0.0), hip=2.5, turned=-14.0, bow=8.0, side=-5.0, head=(-46.0, 4.0, 6.0),
                free=(1.0, 0.45, -2.4), out=(0.5, -0.9, 0.0), left=(1.5, -0.5, 1.5), right=(0.3, -1.05, 0.95), held=1.0, elbows=(0.4, 0.4),
                droop=36.0, fling=0.05, trail=-10.0)
    rise = dict(at=(0.05, 0.22), leaves=300.0, lean=(3.0, 0.0), turned=20.0, bow=-2.0, head=(-2.0, 2.0, 0.0), free=(0.1, -0.1, -1.7),
                left=(0.6, -0.2, 2.5), right=(-0.9, -0.6, 2.1), held=1.0, droop=8.0, fling=0.55, long=0.7, trail=14.0, lids=0.4, streak=16.0)
    blow = dict(at=(0.06, 0.0), leaves=250.0, lean=(13.0, 0.0), turned=44.0, bow=2.0, side=-2.0, head=(-20.0, -8.0, 2.0), free=(1.95, 0.4, -0.95),
                out=(0.4, -1.0, 0.4), left=(1.2, 0.3, 2.5), right=(-1.72, -1.2, 1.35), held=1.0, droop=-3.0, tip=(3.0, 180.0), fling=1.0, long=0.91,
                trail=7.0, lids=0.0, streak=34.0)
    past = {**blow, "lean": (15.0, 0.0), "free": (2.0, 0.4, -0.75), "droop": -4.0, "bow": 4.0}
    slow = dict(at=(0.06, 0.0), leaves=300.0, lean=(7.0, 0.0), hip=2.8, turned=40.0, bow=8.0, head=(-16.0, 4.0, 0.0), free=(1.4, 0.5, -1.7),
                out=(0.6, -0.8, 0.0), left=(1.6, -0.2, 1.7), right=(-1.65, -0.7, 1.4), held=1.0, droop=14.0, fling=0.6, long=0.8, trail=14.0,
                lids=0.3, streak=10.0)
    curtsy = dict(at=(0.05, 0.0), leaves=330.0, lean=(3.0, 0.0), hip=2.12, turned=36.0, bow=20.0, side=4.0, head=(-12.0, 4.0, 8.0),
                  free=(0.85, 0.6, -1.95), out=(0.9, -0.5, 0.0), left=(1.6, -0.5, 0.95), right=(-1.6, -0.5, 0.95), held=1.0, elbows=(0.4, 0.0),
                  droop=33.0, fling=0.16, long=0.5, trail=8.0)
    up = dict(at=(0.02, 0.04), leaves=250.0, hip=2.95, bow=6.0, head=(-12.0, 10.0, 5.0), free=(0.1, 0.0, -1.95), left=(0.8, -0.35, 2.3),
              right=(-0.8, -0.35, 2.3), held=0.7, droop=20.0)
    return act(i, [(0, {}), (3, wind), (5, rise), (7, blow), (8, past), (9, slow), (11, curtsy), (12, up), (13, {})],
               spin=(8, 0, -12, -18, -8, 14, 40, 67, 94, 119, 141, 160, 176, 188)[i], reel=i * 720 / 13)


def fall(i):
    """The yarn runs off. The hanks drop round her feet, the swift shuts like an umbrella, and the bare spindle tips over."""
    jolt = dict(lean=(-8.0, 0.0), leaves=310.0, hip=2.96, turned=20.0, bow=-10.0, head=(4.0, -16.0, -8.0), left=(1.2, -0.3, 2.0),
                right=(-1.3, -0.3, 2.0), held=1.0, swing=(-0.7, 0.0), lids=0.0, tip=(10.0, 0.0), free=(-0.7, -0.2, -1.9), droop=18.0)
    loose = dict(lean=(3.0, 0.0), leaves=330.0, hip=2.96, turned=30.0, head=(-8.0, 0.0, 8.0), left=(1.45, -0.2, 1.5), right=(-1.4, -0.3, 1.6),
                 held=1.0, lids=0.0, droop=34.0, fling=0.3, trail=20.0, free=(-0.3, 0.0, -2.3), shed=(0.0, 0.35), lost=(0.35, 1.2, -0.5, 1.5))
    bare = dict(lean=(-3.0, 0.0), leaves=340.0, hip=3.0, turned=30.0, head=(-8.0, 6.0, -6.0), left=(0.75, -0.2, -0.75), right=(-0.75, -0.2, -0.75),
                held=1.0, elbows=(0.0, -0.6), lids=0.15, droop=80.0, fling=0.0, free=(-0.16, 0.1, -2.9), out=(-0.6, -0.8, 0.0), shed=(1.0, 1.0),
                lost=(1.0, 1.9, -0.5, 0.24))
    tips = {**bare, "at": (0.8, 0.04), "lean": (22.0, 0.0), "turned": 0.0, "lids": 0.0, "lost": (1.0, 2.2, 0.3, 0.24), "left": (1.2, -0.2, 0.6),
            "right": (-1.2, -0.6, 0.8), "bow": -4.0}
    # On her back, a knee up
    flat = {**bare, "at": (1.72, 0.62), "lean": (88.0, 0.0), "turned": -58.0, "hip": 2.85, "bow": -6.0, "head": (-18.0, -8.0, 0.0), "lids": 0.0,
            "lost": (1.0, 2.35, 0.3, 0.24), "free": (-0.25, -0.1, -1.7), "out": (1.0, -0.1, 0.2), "elbows": (-0.2, 1.0), "droop": 87.0,
            "tip": (6.0, 0.0), "hat": 0.35}
    flat = reaching(flat, left=(-1.8, -0.6, 1.9), right=(-3.3, 0.5, 1.7))
    hop = {**flat, "at": (1.72, 0.74), "lean": (84.0, 0.0), "bow": 5.0, "hat": 0.65, "head": (-18.0, 14.0, 0.0)}
    hop = reaching(hop, left=(-1.7, -0.6, 1.3), right=(-3.7, 0.5, 1.0))
    end = {**flat, "at": (1.72, 0.62), "bow": 2.0, "hat": 1.0, "head": (-26.0, 4.0, 10.0), "lids": 1.0}
    end = reaching(end, left=(-1.3, -0.3, 0.86), right=(-3.55, 0.75, 0.25))
    drop = {**flat, "at": (1.72, 0.36), "lean": (70.0, 0.0), "hat": 0.12}
    return act(i, [(0, {}), (1, jolt), (3, loose), (6, bare), (8, tips), (10, drop), (11, flat), (12, hop), (14, end), (15, end)],
               spin=8 + (0, 10, 26, 50, 78, 104, 124, 138, 146, 150, 152, 152, 152, 152, 152, 152)[i], reel=float(min(i, 12) * 50))


STUFFS = dict(
    box=stuff((250, 208, 142), (96, 56, 26), 1.0, 0.36),
    skin=stuff((255, 226, 178), (104, 62, 36), 0.9, 0.22),
    bodice=stuff((70, 170, 164), (8, 46, 52), 1.0, 0.45),
    satin=stuff((226, 62, 96), (84, 8, 34), 1.0, 0.3),
    cheek=stuff((255, 160, 140), (190, 90, 80), 1.0, 0.0, 0.0),
    lash=stuff((44, 28, 40), (24, 14, 22), 1.0, 0.0, 0.6),
    glint=stuff((255, 250, 236), (255, 250, 236), 0.4, 0.0, 0.0),
    whorl=stuff((255, 200, 84), (104, 58, 8), 1.0, 0.3),
    yarn1=stuff((255, 226, 150), (120, 76, 24), 1.0, 0.25, 0.8),
    yarn2=stuff((250, 150, 140), (124, 36, 46), 1.0, 0.3, 0.8),
    yarn3=stuff((224, 66, 104), (86, 8, 36), 1.0, 0.35, 0.8),
    trace=stuff((150, 224, 214), (40, 110, 110), 0.9, 0.0, 0.0, True),
    yarnline=stuff((255, 196, 176), (150, 70, 70), 1.0, 0.0, 0.0, True),
    hair=stuff((92, 56, 62), (34, 14, 24), 1.0, 0.5),
    yarn4=stuff((86, 190, 184), (10, 54, 62), 1.0, 0.35, 0.8),
)

FOES = {
    "dancer": dict(make=functools.partial(dancer, swift, small), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(170, 8, 76),
                   stuffs=STUFFS, **VIEW),
}
