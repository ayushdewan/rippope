"""The yarn winder, awake: a turned doll on the point of her spindle. Her skirt is the six-armed swift, with hanks of yarn over its pegs for flounces,
and it turns while she stands still. She holds the bobbin that is being filled over her head, and more bobbins hang from the arms on their threads.
Her hat is a hand spindle, with its polished whorl for a brim.

She is built as the viewer sees her, not along -x: x is to the right, the hero is at -x, and -y is toward the viewer. `sixfold` makes one limb six
times over; the runaway wheel is made with it too. What can be exchanged are functions: `dancer(SKIRT, CHARGE, **pose)`, the skirt and what hangs
from it on threads; also how it hangs (HANG), her HAT, the PROP in her hands, the THREAD that runs to it, the GROUND she stands on, and her ARMs.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from clock import at, bent, turned
from kit import TAU, Foe, aim, curve, keys, move, scale, stuff, turn, unit, v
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


def loosened(p, k, tier, w, hub, lift=0.0):
    """The way `w` of a hank as the sheet sees it, once it slips off its peg or falls to the floor. A thick one lies higher there, by `lift`."""
    w = w @ hub[:3, :3].T + hub[:3, 3]
    which, far = p["slip"]
    if tier == 1 and far and k in (which, (which - 1) % 6):
        u = np.linspace(0, 1, len(w)) if k != which else np.linspace(1, 0, len(w))
        w = w - np.outer(u ** 1.6, v(0.12, 0.1, 0.62)) * far
    t = p["shed"][tier]
    if t > 0:
        there = heaped(p, k, tier, len(w)) + v(0, 0, lift)
        s = min(1.0, t)
        # Down as things fall, and wider at once
        w = np.column_stack([w[:, :2] + (there[:, :2] - w[:, :2]) * (s * (2 - s)), w[:, 2] + (there[:, 2] - w[:, 2]) * s ** 1.7])
    return w

def swift(f, p, hub, tiers=TIERS):
    """Six arms hinged to the hub like the ribs of an umbrella, and the tiers of hanks."""
    def rib(k):
        with f.frame(move(HUB, 0, 0), turn("y", rib_at(p, k))):
            turned(f, "box", v(-0.06, 0, 0), v(RIB + 0.1, 0, 0), [(0.045, 0), (0.05, 0.05), (0.075, 0.1), (0.05, 0.16), (0.062, 0.5), (0.045, 0.86),
                                                                  (0.07, 0.9),
                                                                  (0.07, 0.95), (0.04, 0.97), (0.03, 1)], 14)
            f.rod("brass", (0, -0.085, 0), (0, 0.085, 0), 0.075, segs=14)
            for (s, *_), high in zip(tiers, (0.22, 0.3)):
                turned(f, "box", v(RIB * s, 0, 0), v(RIB * s, 0, high), [(0.035, 0), (0.03, 0.72), (0.055, 0.78), (0.06, 0.88), (0.02, 1)], 10)

    sixfold(f, hub, p["spin"], rib)

    def flounce(k):
        back = np.linalg.inv(hub @ turn("z", p["spin"] + 60.0 * k))
        for tier, (s, r, sag, mat) in enumerate(tiers):
            w = loosened(p, k, tier, swag(p, k, s, sag), hub, max(r - 0.15, 0.0)) @ back[:3, :3].T + back[:3, 3]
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


def hung(f, p, hub, charge, n=1, half=0.27, low=0.21, thread=1.0):
    """The bobbins on their threads. They hang from the ends of the arms, or stand out when she spins. With `n` more than 1 there are more of them
    all around the hem, and `charge` is told which is which. `half` of one is over its middle, and that lies `low` over the floor in the end."""
    for i in range(6 * n):
        k, j = divmod(i, n)
        end = on_rib(p, k, 1.0, -0.02)
        a = math.radians(p["spin"] + 60.0 * k)
        if j:
            u = j / n
            end = end + (on_rib(p, k + 1, 1.0, -0.02) - end) * u
            end = end * v(1, 1, 0) * (1 + 0.155 * 4 * u * (1 - u)) + end * v(0, 0, 1)
            a += math.radians(60.0 * u)
        end = at(hub, *end)
        trail = math.radians(p["trail"])
        out = v(math.cos(a - trail), math.sin(a - trail), 0)
        q = p["fling"] * math.pi / 2
        d = hub[:3, :3] @ out * math.sin(q) - v(0, 0, 1) * math.cos(q)
        d = unit(d + v(*p["swing"], 0) * math.cos(q))
        long = p["long"] * thread
        # Where the floor is in the way they lie down on it
        room = (end[2] - low) / (long + half)
        if -d[2] > room:
            c = max(min(room, 1.0), -0.2)
            flat = unit(d * v(1, 1, 0) + v(math.cos(1.9 * i), 0.8 * math.sin(1.9 * i), 0) * 0.2)
            d = flat * math.sqrt(1 - c * c) - v(0, 0, c)
        with f.passing(aim(end + d * long, -d, up=v(math.cos(a), math.sin(a), 0.01))):
            f.rod("thread", (0, 0, 0), (0, 0, long), 0.022, segs=8)
            f.lathe("brass", [(0.01, -0.06), (0.05, -0.05), (0.04, 0.0), (0.01, 0.02)], 10)
            with f.frame(move(0, 0, -half)):
                charge(f) if n == 1 else charge(f, j)
        # The trace it leaves in the air
        far = np.linalg.norm((end + d * (long + half) - hub[:3, 3]) @ hub[:3, :3])
        t = np.radians(np.linspace(3, 3 + max(p["streak"], 0.01), 14))
        shown = p["streak"] > 18
        with f.named("streak"), f.passing(hub @ turn("z", p["spin"] + 60.0 * (k + j / n) - p["trail"])):
            z = (hub[:3, :3].T @ (end + d * (long + half) - hub[:3, 3]))[2]
            f.tube("trace" if n == 1 else f"trace{j}", np.stack([far * np.cos(-t), far * np.sin(-t), 0 * t + z], 1) if shown else np.outer(np.linspace(0, 1e-3, 14), v(1, 0, 0)),
                   0.09 * np.linspace(1, 0.0, 14) ** 0.8 * min(1.0, p["streak"] / 25) + 0.004 if shown else 1e-4, 10)


def drawn(f, p, hub, to, tiers=TIERS, thick=0.026):
    """The yarn on its way from the skirt up to the bobbin. It leaves the hem on the hero's side, wherever the hem is there just now."""
    s, _, sag, _ = tiers[-1]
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
    f.tube("yarnline", line, thick, 8)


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


def spool(f, p, waist, ends, load=None, over=0.2):
    """The bobbin that she fills, held between her hands, or another `load` that lies `over` them. Returns where the yarn meets it."""
    a, b = ends
    middle = (a + b) / 2 + waist[:3, 2] * over
    middle = middle + (a + waist[:3, 2] * 0.24 - middle) * p["held"]
    gone, *there = p["lost"]
    middle = middle + (v(*there) - middle) * gone
    with f.frame(aim(middle, waist[:3, 0] * (1 - gone) + v(0.5, 0.85, 0) * gone, up=(0, 0, 1))), f.spinning("z", p["reel"]):
        if load:
            load(f)
        else:
            bobbin(f, "yarn1", 0.2, 0.46)
            f.rod("steel", (0, 0, -0.34), (0, 0, 0.34), 0.035, segs=10)
    return middle + v(-0.17, -0.02, -0.04)


def dancer(skirt, charge, HANG=hung, HAT=spindle, PROP=spool, THREAD=drawn, GROUND=None, ARM=None, **pose):
    p = {**REST, **pose}
    f = Foe()
    base, hips, waist = stands(p)
    if GROUND:
        GROUND(f, p)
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
    HANG(f, p, hub, charge)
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
        HAT(f)
    # Arms, and the bobbin that they hold between them
    ends = []
    for s, name in ((1, "left"), (-1, "right")):
        low, fore = p["elbows"]
        w = (ARM or arm)(f, at(waist, s * 0.33, 0, 0.98), at(waist, *p[name]), waist[:3, :3] @ v(s, -fore, -low), waist[:3, :3] @ v(-s, 0, 0.6))
        ends.append(w)
    end = PROP(f, p, waist, ends)
    if THREAD:
        THREAD(f, p, hub, end)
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


def act(i, poses, start=None, **fixed):
    """Frame `i` on the way through `poses`, each a frame number and what differs then from the start."""
    start = start or START
    return {**start, **play(i, start, poses, **fixed)}


def hit(i, start=None):
    """She is pushed out of the pirouette, her eyes fly open and a hank slips; a wobble back, and she has it again."""
    back = dict(lean=(-12.5, 3.0), hip=2.92, leaves=290.0, turned=20.0, bow=-10.0, side=-10.0, head=(8.0, -14.0, -14.0), free=(-0.9, -0.2, -1.75),
                left=(0.95, -0.4, 2.0), right=(-1.35, -0.3, 2.1), held=1.0, tip=(15.0, 0.0), swing=(-1.0, -0.2), lids=0.0, slip=(4, 0.8), droop=18.0)
    over = dict(lean=(-8.0, 2.0), hip=2.8, leaves=300.0, turned=28.0, bow=-4.0, side=-4.0, head=(0.0, -4.0, -8.0), free=(-1.0, -0.2, -1.7),
                left=(1.3, -0.4, 1.7), right=(-1.4, -0.3, 1.6), held=1.0, tip=(-9.0, 0.0), swing=(0.5, 0.1), lids=0.0, slip=(4, 1.0), droop=30.0)
    fore = dict(lean=(5.0, 0.0), leaves=225.0, turned=42.0, bow=5.0, side=3.0, free=(-0.4, -0.2, -1.95), left=(0.7, -0.3, 2.35),
                right=(-0.7, -0.3, 2.3), held=0.6, tip=(5.0, 0.0), swing=(-0.3, 0.0), lids=0.5, slip=(4, 0.5))
    return act(i, [(0, {}), (1, back), (3, over), (5, fore), (7, dict(slip=(4, 0.0)))], start, spin=8 + (0, 16, 30, 40, 47, 52, 57, 60)[i],
               reel=(0, 40, 90, 150, 210, 270, 320, 360)[i])


def strike(i, start=None):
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
    return act(i, [(0, {}), (3, wind), (5, rise), (7, blow), (8, past), (9, slow), (11, curtsy), (12, up), (13, {})], start,
               spin=(8, 0, -12, -18, -8, 14, 40, 67, 94, 119, 141, 160, 176, 188)[i], reel=i * 720 / 13)


def fall(i, start=None):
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
    return act(i, [(0, {}), (1, jolt), (3, loose), (6, bare), (8, tips), (10, drop), (11, flat), (12, hop), (14, end), (15, end)], start,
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


# ---------------------------------------------------------------------------------------------------------------------
# The sparge arms: six copper pipes full of holes that turn over a tun of mash and rain on it
# ---------------------------------------------------------------------------------------------------------------------
STAGE, TUN, MASH = 0.46, 2.02, 0.4  # how high her point is, how wide the tun, and how high the mash stands in it
JETS = (0.36, 0.6, 0.82, 1.0)  # where on an arm it rains
FALLING = 4  # drops of one hole that are in the air at once
WET = dict(rain=1.0, fallen=0.0, shade=(-0.3, 0.3, 1.2), lid=(0.0, 0.0, 0.0, 0.0, 0.0), crown=(0.0, 0.0))


def pipes(f, p, hub):
    """Her skirt, as flat as that of a ballerina: six pipes from a cup, tied by a ring, with a cap at every end."""
    def pipe(k):
        with f.frame(move(HUB, 0, 0), turn("y", rib_at(p, k))):
            f.rod("copper", (-0.1, 0, 0), (RIB, 0, 0), 0.105, segs=16)
            for x in (0.02, RIB - 0.08):
                with f.frame(move(x, 0, 0), turn("y", 90)):
                    f.lathe("brass", [(0.09, -0.07), (0.145, -0.06), (0.145, 0.06), (0.09, 0.07)], 16, crease=50)
            with f.frame(move(RIB, 0, 0), turn("y", 90)):
                f.lathe("brass", [(0.105, 0), (0.09, 0.07), (0.045, 0.1), (0.045, 0.17), (0.02, 0.17)], 14, crease=50)
            # The holes, in two rows
            for i in range(6):
                for s in (-1, 1):
                    with f.frame(move(0.27 + 0.2 * i + 0.05 * s, s * 0.101, 0.028), turn("x", -s * 78)):
                        f.lathe("pit", [(0.034, 0), (0.03, 0.008), (0.006, 0.008)], 10)

    sixfold(f, hub, p["spin"], pipe)
    with f.frame(hub):
        f.lathe("brass", [(0.05, -0.16), (0.2, -0.16), (0.33, -0.06), (0.35, 0.08), (0.3, 0.12), (0.05, 0.12)], 28)


def rain(f, p, hub, charge):
    """What falls from the arms. When she spins fast it does not fall any more, it flies. A clip that ends some arms farther round names them,
    so that the same drops hang there as at the beginning."""
    far = min(p["fling"], 1.0)
    out = max(far - 0.1, 0.0) / 0.9
    base = hub[:3, 3]
    for k in range(6):
        nth = (k + p.get("arms", 0)) % 6
        for j, s in enumerate(JETS):
            start = on_rib(p, k, s, -0.1)
            a0 = math.atan2(start[1], start[0])
            r0 = math.hypot(start[0], start[1])

            def path(u):
                """Where a drop is when it has done the part `u` of its way."""
                a = a0 - math.radians(p["trail"] * 1.5 + 34 * out) * u
                r = r0 + u * out * (0.7 + 0.55 * s)
                q = hub[:3, :3] @ v(r * math.cos(a), r * math.sin(a), start[2]) + base
                drop = q[2] - MASH
                return v(q[0], q[1], q[2] - drop * u * (0.35 + 0.65 * u) * (1 - 0.86 * out))

            for n in range(FALLING):
                u = (n + (p["falling"] * 2 + j * 0.37 + nth * 0.23) % 1) / FALLING
                at_, way = path(u), path(u) - path(u - 0.03)
                size = p["rain"] * min(1.0, 9 * u, 9 * (1 - u) + 0.3)
                if size > 0.03:
                    m = aim(at_, way, up=(1, 0.2, 0)) @ scale(0.055 * size, 0.055 * size, (0.23 + 0.14 * out) * (0.4 + 0.6 * size))
                else:
                    m = aim(at_, way, up=(1, 0.2, 0)) @ scale(1e-4)
                with f.passing(m, lit=move(0, 0, 60) @ m):
                    f.lathe("drop" if (n + j + nth) % 3 else "drop2", [(0.05, -1), (0.75, -0.6), (1.0, -0.2), (0.7, 0.4), (0.05, 1.0)], 8, crease=170)
    # The jets that reach the hero
    for k in range(6):
        t = np.linspace(0, 1, 14)
        q = np.array([on_rib(p, k, 1.1, 0.0)] * 14)
        a, r = np.arctan2(q[:, 1], q[:, 0]) - np.radians(48) * t ** 1.2 * out, np.hypot(q[:, 0], q[:, 1]) + 1.66 * out * t
        way = np.stack([r * np.cos(a), r * np.sin(a), q[:, 2] - 0.12 * t * t], 1) @ hub[:3, :3].T + base
        shown = p["streak"] > 12
        with f.named("streak"), f.passing(move(0, 0, 0), lit=move(0, 0, 60)):
            for mat, big in (("jet", 0.115), ("jet2", 0.05)):
                w = way - v(0, 0.06, 0) * (mat == "jet2")
                f.tube(mat, w if shown else np.outer(t * 1e-3, v(1, 0, 0)),
                       big * (0.35 + 0.9 * np.sin(np.pi * (0.12 + 0.86 * t)) ** 0.8) if shown else 1e-4, 10)


def bun(f):
    """No hat under a parasol, only her hair, combed into her forehead and put up with a pin."""
    f.ball("hair", (0, -0.045, -0.085), (0.33, 0.33, 0.275), 28)
    f.ball("hair", (0, 0.05, 0.2), (0.17, 0.17, 0.15), 20)
    f.rod("brass", (-0.26, 0.05, 0.25), (0.26, 0.05, 0.16), 0.022, segs=8)
    for s in (-1, 1):
        f.ball("brass", (s * 0.26, 0.05, 0.25 if s < 0 else 0.16), 0.045, 12)


def parasol(f, p, waist, ends):
    """The copper lid of the tun, on a stick: she carries it as a parasol, and it does not help, for the rain comes from below it."""
    hand_ = ends[0] + waist[:3, 2] * 0.06
    way = unit(waist[:3, :3] @ v(*p["shade"]))
    gone, x, y, z, tilt = p["lid"]
    top = aim(hand_ + way * 1.42, way, up=waist[:3, 0])
    if gone:
        there = move(x, y, z) @ turn("y", tilt)
        q = min(gone, 1.0)
        top = aim(top[:3, 3] * (1 - q) + there[:3, 3] * q, unit(way * (1 - q) + there[:3, 2] * q + v(1e-4, 0, 0)), up=(1, 0, 0))
    with f.frame(top):
        f.rod("brass", (0, 0, -1.66), (0, 0, 0.1), 0.036, segs=10)
        f.ball("brass", (0, 0, -1.68), 0.07, 14)
        f.lathe("under", [(1.12, -0.02), (0.8, 0.2), (0.4, 0.34), (0.05, 0.36)], 40, crease=80)
        for k in range(8):
            with f.passing(turn("z", 45 * k + p["reel"])):
                a = np.linspace(0, 45, 7)
                f.lathe("copper" if k % 2 else "copper2", [(1.14, -0.02), (1.1, 0.07), (0.86, 0.26), (0.5, 0.4), (0.1, 0.45)], 6, arc=(0.0, 45.0))
                f.tube("brass", np.stack([1.13 * np.cos(np.radians(a)), 1.13 * np.sin(np.radians(a)), -0.02 - 0.09 * np.sin(np.pi * a / 45)], 1),
                       0.034, 8)
        f.lathe("brass", [(0.16, 0.42), (0.14, 0.47), (0.05, 0.5), (0.05, 0.56), (0.09, 0.6), (0.09, 0.66), (0.02, 0.7)], 18, crease=60)
    return hand_


def tun(f, p):
    """The shallow copper tun that she dances in, on the pivot of the arms, with the mash and the rings of the rain on it."""
    for k in range(9):
        a = (k + 0.25) / 9 * TAU
        with f.frame(move((TUN - 0.2) * math.cos(a), (TUN - 0.2) * math.sin(a), 0)):
            f.lathe("black", [(0.05, 0), (0.12, 0), (0.12, 0.04), (0.08, 0.08), (0.1, 0.2), (0.05, 0.2)], 14, crease=50)
    r = TUN - 0.04
    f.lathe("copper2", [(r - 0.5, 0.14), (r - 0.1, 0.16), (r - 0.02, 0.24), (r, 0.36), (r + 0.01, 0.56)], 64, crease=60)
    f.lathe("copper", [(r + 0.01, 0.55), (r + 0.06, 0.56), (r + 0.075, 0.6), (r + 0.05, 0.645), (r - 0.05, 0.645), (r - 0.09, 0.6), (r - 0.1, 0.2)],
            64, crease=50)
    f.lathe("brass", [(r - 0.01, 0.4), (r + 0.045, 0.41), (r + 0.045, 0.47), (r, 0.48)], 64, crease=40)
    for k in range(40):
        a = (k + 0.5) / 40 * TAU
        f.rivets("copper", [((r - 0.005) * math.cos(a), (r - 0.005) * math.sin(a), 0.31)], 0.035, (math.cos(a), math.sin(a), 0))
    f.lathe("mash", [(TUN - 0.1, MASH), (0.05, MASH + 0.01)], 60)
    f.lathe("brass", [(0.26, MASH), (0.24, MASH + 0.03), (0.07, MASH + 0.05), (0.05, STAGE), (0.01, STAGE)], 20, crease=50)
    for i in range(11):
        a, r = i * 2.4 + 0.4, 0.55 + 1.2 * ((i * 0.618) % 1)
        t = (p["falling"] + i * 0.37) % 1
        size = p["rain"] * (0.08 + 0.22 * t)
        with f.passing(move(r * math.cos(a), r * math.sin(a), MASH + 0.02) @ scale(max(size, 1e-4), max(size, 1e-4), 1 if size > 0.01 else 1e-4)):
            f.lathe("ring", [(1.0, 0.0), (1.0 - 0.34 * (1 - t) - 0.06, 0.012)], 24)
    # Where she falls in: mash and water go up in a crown
    s, x = p["crown"]
    for i in range(16):
        a = i / 16 * TAU
        r = (0.75 + 0.85 * s) * (1 + 0.2 * (i % 2))
        high = 3.6 * s * (1 - s) * (0.75 + 0.5 * (i * 0.618 % 1))
        q = v(x + r * math.cos(a), 0.6 * r * math.sin(a), MASH + 1.5 * high)
        big = 0.0 if not 0 < s < 1 else (0.17 - 0.07 * (i % 3) / 2) * (1 - 0.4 * s)
        with f.passing(move(*q) @ turn("z", math.degrees(a)) @ turn("y", 60 * (s - 0.3)) @ scale(max(big, 1e-4), max(big, 1e-4),
                                                                                                 max(big * 1.8, 1e-4)), lit=move(0, 0, 60)):
            f.ball("drop" if i % 3 else "mash", (0, 0, 0), 1.0, 12)


def sparge_idle(i):
    """She stands under her parasol with a hand out, to feel whether it still rains, and it rains from her own skirt."""
    out = idle(i)
    w = i / 24 * TAU
    return {**out, **WET, "at": (0.0, STAGE), "droop": 7.0, "fling": 0.03, "falling": i / 24, "reel": 90.0 * i / 24, "held": 1.0, "lids": 1.0,
            "left": (0.62, -0.42, 1.3 + 0.02 * math.sin(w)), "right": (-1.5, -0.45, 1.42 + 0.05 * math.sin(w - 0.6)), "elbows": (0.35, 0.1),
            "head": (REST["head"][0] + 4, 4 + 1.5 * math.sin(w - 1.4), 7.0 + 2.5 * math.sin(w - 0.9))}


START_SPARGE = {**REST, **sparge_idle(0)}


def staged(out, i, last, more):
    """A pose of the winder as she does it in her tun: on the pivot, with the rain going on."""
    x, z = out["at"] if out["at"] != START_SPARGE["at"] else (0.0, 0.0)
    return {**out, "at": (x, z + STAGE), "slip": (0, 0.0), "falling": (i / last) % 1, **more}


def sparge_hit(i):
    if i in (0, 7):
        return {**START_SPARGE, "spin": START_SPARGE["spin"] + (60 if i else 0), "arms": 1 if i else 0}
    out = hit(i, START_SPARGE)
    more = keys(i, dict(shade=[(0, WET["shade"]), (1, (-0.05, 0.1, 1.2)), (3, (0.0, 0.0, 1.2)), (5, (-0.1, 0.2, 1.2)), (7, WET["shade"])],
                 droop=[(0, 7.0), (1, 2.0), (3, 16.0), (5, 5.0), (7, 7.0)], rain=[(0, 1.0), (1, 0.7), (3, 0.8), (7, 1.0)],
                 fling=[(0, 0.03), (1, 0.34), (3, 0.16), (7, 0.03)],
                 left=[(0, START_SPARGE["left"]), (1, (0.8, -0.4, 1.25)), (3, (0.95, -0.4, 1.1)), (5, (0.6, -0.4, 1.25)), (7, START_SPARGE["left"])]))
    return staged(out, i, 7, {**more, "arms": 1})


def sparge_strike(i):
    """She winds herself up, and the rain that fell round her feet goes out flat, through the hero."""
    if i in (0, 13):
        return {**START_SPARGE, "spin": START_SPARGE["spin"] + (180 if i else 0), "arms": 3 if i else 0}
    out = strike(i, START_SPARGE)
    more = keys(i, dict(shade=[(0, WET["shade"]), (3, (0.0, 0.2, 1.2)), (5, (-0.1, 0.1, 1.2)), (7, (0.4, 0.1, 1.1)), (9, (0.3, 0.0, 1.1)),
                       (11, (0.3, 0.2, 1.2)), (13, WET["shade"])],
                 droop=[(0, 7.0), (3, 20.0), (5, 5.0), (7, -5.0), (8, -5.0), (9, 4.0), (11, 17.0), (13, 7.0)],
                 left=[(0, START_SPARGE["left"]), (3, (0.7, -0.5, 1.2)), (5, (0.7, -0.35, 1.05)), (7, (1.1, -0.1, 1.25)), (9, (1.2, -0.2, 1.45)),
                       (11, (1.0, -0.4, 1.4)),
                       (13, START_SPARGE["left"])]))
    more["reel"] = 90.0 * 4 * i / 13
    return staged(out, i, 13, {**more, "arms": 3 if i > 6 else 0})


def sparge_fall(i):
    """The rain stops. She looks, slips on the wet pivot and sits down in her own mash; then the lid comes down over her eyes."""
    jolt = dict(lean=(-7.0, 0.0), turned=18.0, bow=-8.0, head=(6.0, -14.0, -8.0), left=(0.95, -0.4, 1.05), right=(-1.5, -0.4, 1.9), lids=0.0,
                tip=(9.0, 0.0), free=(-0.7, -0.2, -1.9), droop=2.0, rain=0.6, fling=0.2, shade=(0.15, 0.1, 1.2))
    dry = dict(lean=(1.0, 0.0), turned=26.0, bow=10.0, head=(4.0, 30.0, 0.0), left=(0.5, -0.45, 1.25), right=(-1.05, -0.8, 1.15), lids=0.25,
               free=(-0.1, -0.16, -2.1), droop=18.0, rain=0.0, shade=(0.0, 0.2, 1.2))
    slip_ = dict(at=(0.5, STAGE + 0.12), lean=(20.0, 0.0), turned=8.0, bow=-14.0, head=(6.0, -14.0, 10.0), left=(1.25, -0.4, 1.4),
                 right=(-1.5, -0.3, 1.7),
                 lids=0.0, free=(1.2, -0.5, -1.5), out=(1.0, -0.4, 0.3), droop=12.0, rain=0.0, shade=(0.6, 0.1, 1.0), lid=(0.4, 0.4, 0.0, 5.7, 20.0))
    air = dict(at=(1.65, STAGE + 1.0), lean=(66.0, 0.0), turned=-40.0, hip=2.7, bow=34.0, head=(34.0, -10.0, 4.0), left=(1.3, -0.5, 1.8),
               right=(-1.35, -0.5, 1.7), lids=0.0, free=(1.0, -0.5, -1.9), out=(1.0, -0.2, 0.2), droop=40.0, rain=0.0, elbows=(0.2, 0.3),
               lid=(1.0, 0.1, 0.0, 6.1, -14.0))
    sits = dict(at=(2.36, 0.94), lean=(98.0, 0.0), turned=-72.0, hip=2.55, bow=66.0, head=(52.0, 4.0, 4.0), left=(1.35, -0.3, 0.9),
                right=(-1.25, -0.6, 1.0),
                lids=0.0, free=(1.0, -0.4, -2.1), out=(1.0, -0.2, 0.2), droop=74.0, rain=0.0, elbows=(0.1, 0.0), lid=(1.0, -0.7, 0.0, 5.6, 16.0))
    back = {**sits, "bow": 56.0, "free": (0.75, -0.4, -2.3), "head": (52.0, 0.0, 8.0), "left": (1.15, -0.35, 0.5), "right": (-1.1, -0.7, 0.55),
            "lid": (1.0, -1.1, 0.0, 4.3, -10.0)}
    looks = {**back, "bow": 60.0, "head": (50.0, -20.0, 4.0), "lid": (1.0, -1.05, 0.0, 3.2, 6.0), "free": (0.55, -0.42, -2.4)}
    under = {**looks, "bow": 52.0, "head": (50.0, 10.0, 8.0), "lids": 1.0, "lid": (1.0, -1.05, -0.05, 2.55, -12.0), "free": (0.3, -0.45, -2.45)}
    end = {**under, "bow": 54.0, "head": (50.0, 12.0, 10.0), "lid": (1.0, -1.05, -0.05, 2.5, -16.0), "free": (0.22, -0.45, -2.45)}
    out = act(i, [(0, {}), (1, jolt), (3, dry), (4.4, dry), (6, slip_), (7.4, air), (9, sits), (10.4, back), (11.6, looks), (13, under), (15, end)],
              START_SPARGE,
              spin=8 + (0, 8, 18, 26, 32, 36, 42, 50, 56, 60, 60, 60, 60, 60, 60, 60)[i],
              reel=float((0, 20, 34, 40, 44, 60, 90, 130, 170, 210, 240, 262, 270, 270, 270, 270)[i]))
    return {**out, "falling": (i / 16) % 1, "crown": ((i - 8.2) / 3.6, 0.1) if 8.2 < i < 11.8 else (0.0, 0.0), "slip": (0, 0.0), "streak": 0.0}


SPARGE = {
    **STUFFS,
    "bodice": stuff((60, 128, 178), (10, 32, 64), 1.0, 0.45),
    "satin": stuff((244, 190, 74), (104, 58, 8), 1.0, 0.3),
    "hair": stuff((190, 78, 44), (70, 20, 12), 1.0, 0.45),
    "pit": stuff((58, 26, 28), (24, 10, 14), 1.0, 0.0, 0.0),
    "under": stuff((120, 52, 48), (40, 14, 18), 1.0, 0.5),
    "mash": stuff((232, 180, 92), (100, 60, 20), 1.0, 0.3),
    "ring": stuff((255, 238, 190), (120, 84, 40), 0.8, 0.0, 0.5),
    "drop": stuff((128, 196, 255), (20, 76, 128), 1.0, 0.0, 0.35, True),
    "drop2": stuff((226, 246, 255), (40, 100, 140), 0.8, 0.0, 0.35, True),
    "jet": stuff((124, 192, 252), (18, 70, 122), 1.0, 0.0, 0.6, True),
    "jet2": stuff((240, 252, 255), (40, 100, 140), 0.6, 0.0, 0.0, True),
}
FOES["dancer_sparge"] = dict(make=functools.partial(dancer, pipes, None, HANG=rain, HAT=bun, PROP=parasol, THREAD=None, GROUND=tun),
                             clips=dict(idle=sparge_idle, hit=sparge_hit, strike=sparge_strike, fall=sparge_fall), room=(120, 13, 60), stuffs=SPARGE,
                             **VIEW)


# ---------------------------------------------------------------------------------------------------------------------
# The roving frame: flyers for arms, and fat soft bobbins
# ---------------------------------------------------------------------------------------------------------------------
PUFFS = ((0.5, 0.2, 0.16, "yarn2"), (0.985, 0.27, 0.26, "yarn3"))  # her tiers are of rove, which is as thick as a finger


def package(f, r, long, mat="yarn1"):
    """Rove on its wooden tube, along z: round shoulders at both ends, and soft rings."""
    h = long / 2
    for s in (-1, 1):
        f.lathe("box", [(0.02, s * (h + 0.07)), (0.1, s * (h + 0.07)), (0.1, s * (h - 0.1)), (0.02, s * (h - 0.1))][::-s], 16)
    z = np.linspace(-h, h, 27)
    line = r * np.interp(np.abs(z) / h, (0, 0.55, 0.85, 1), (1, 0.98, 0.72, 0.34)) - 0.022 * (0.5 - 0.5 * np.cos(np.arange(27) / 4 * TAU))
    f.lathe(mat, [(0.03, z[0]), *zip(line, z), (0.03, z[-1])], 26, crease=70)


def flyer(f, wide, top, low, r=0.062):
    """The fork that turns around a bobbin and winds the rove on: a boss, two legs, and the foot at the end of one that presses on it. Its boss is
    `top` over the origin."""
    f.lathe("steel", [(0.03, top - 0.1), (0.1, top - 0.1), (0.12, top - 0.02), (0.07, top + 0.06), (0.03, top + 0.06)], 16, crease=60)
    for s in (-1, 1):
        leg_ = curve([(0, 0, top - 0.03), (s * wide * 0.62, 0, top - 0.02), (s * wide, 0, top - 0.2), (s * wide, 0, (top + low) / 2),
                      (s * wide, 0, low)], 22)
        f.tube("steel", leg_, r, 10)
        f.ball("brass", (s * wide, 0, low), r * 1.5, 10)


def fat(f):
    """What hangs at her hem: a fat white bobbin in its flyer."""
    package(f, 0.27, 0.56)
    flyer(f, 0.345, 0.42, -0.24)


def flyer_arm(f, shoulder, wrist, way, palm):
    """Her arms are the two legs of a flyer: steel tubes without an elbow, and for a hand the foot that presses the rove."""
    elbow, wrist = bent(shoulder, wrist, UPPER, FORE, way)
    f.ball("brass", shoulder, 0.14, 18)
    line = curve([shoulder, shoulder * 0.42 + elbow * 0.58, elbow * 0.9 + (shoulder + wrist) * 0.05, elbow * 0.42 + wrist * 0.58, wrist], 40)
    f.tube("steel", line, [0.105, 0.1, 0.085, 0.07, 0.06], 16)
    for i in (5, 34):
        with f.frame(aim(line[i], line[i + 1] - line[i - 1])):
            f.lathe("brass", [(0.07, -0.06), (0.125 if i < 9 else 0.09, -0.05), (0.125 if i < 9 else 0.09, 0.05), (0.07, 0.06)], 16, crease=50)
    with f.frame(aim(wrist, line[-1] - line[-4], up=palm)):  # z out along the foot, x out of the palm
        f.ball("brass", (0, 0, 0), 0.085, 14)
        f.tube("steel", curve([(0, 0, 0.02), (-0.03, 0, 0.14), (0.05, 0, 0.29)], 12), [0.04, 0.11, 0.09], 14, flat=0.4, up=(1, 0, 0))
    return wrist


def cap(f):
    """Her hat is the head of a flyer: a steel bell with a red band, and the slot that the rove goes in by."""
    f.lathe("steel", [(0.05, -0.05), (0.36, -0.05), (0.42, -0.01), (0.41, 0.03), (0.3, 0.07), (0.05, 0.08)], 34, crease=60)
    f.lathe("satin", [(0.05, 0.06), (0.3, 0.06), (0.285, 0.15), (0.05, 0.15)], 30, crease=60)
    f.lathe("steel", [(0.05, 0.14), (0.275, 0.14), (0.24, 0.24), (0.13, 0.33), (0.09, 0.36), (0.09, 0.46), (0.03, 0.47)], 30, crease=60)
    f.ball("brass", (0, 0, 0.49), 0.075, 14)


def muff(f):
    package(f, 0.38, 0.84)
    f.rod("steel", (0, 0, -0.56), (0, 0, 0.56), 0.04, segs=10)


def rove_idle(i):
    return {**idle(i), "left": (0.33, -0.12, 2.6), "right": (-0.33, -0.12, 2.6), "elbows": (0.0, 0.0), "droop": 21.0}


def rove(clip):
    """A clip of the winder from her own stand; the bobbin that she loses is thicker."""
    start = {**REST, **rove_idle(0)}

    def pose(i):
        p = clip(i, start)
        gone, x, y, z = p["lost"]
        return {**p, "lost": (gone, x, y, max(z, 0.39))}
    return pose


ROVE = {
    **STUFFS,
    "bodice": stuff((232, 92, 54), (92, 22, 12), 1.0, 0.45),
    "steel": stuff((202, 220, 242), (34, 42, 64), 1.0, 0.36),
    "satin": stuff((232, 92, 54), (92, 22, 12), 1.0, 0.3),
    "hair": stuff((206, 112, 60), (80, 32, 14), 1.0, 0.45),
    "yarn1": stuff((255, 246, 222), (112, 82, 62), 0.7, 0.16, 0.8),
    "yarn2": stuff((250, 218, 190), (120, 72, 56), 0.9, 0.25, 0.8),
    "yarn3": stuff((255, 246, 226), (112, 82, 62), 0.7, 0.22, 0.8),
    "yarnline": stuff((255, 244, 220), (130, 96, 72), 0.8, 0.0, 0.6, True),
    "trace": stuff((240, 236, 226), (110, 100, 120), 0.8, 0.0, 0.0, True),
}
FOES["dancer_rove"] = dict(
    make=functools.partial(dancer, functools.partial(swift, tiers=PUFFS), fat, HANG=functools.partial(hung, half=0.48, low=0.44), HAT=cap,
                           PROP=functools.partial(spool, load=muff, over=0.36), THREAD=functools.partial(drawn, tiers=PUFFS, thick=0.05),
                           ARM=flyer_arm),
    clips=dict(idle=rove_idle, hit=rove(hit), strike=rove(strike), fall=rove(fall)), room=(164, 8, 70), stuffs=ROVE, **VIEW)


# ---------------------------------------------------------------------------------------------------------------------
# The ring frame: tubes of finished yarn round the hem, in every color
# ---------------------------------------------------------------------------------------------------------------------
def tube_(f, j):
    """A slim paper tube, full of yarn: it is thickest near its lower end, as they come from the ring frame."""
    f.lathe("paper_", [(0.02, -0.3), (0.075, -0.3), (0.055, 0.32), (0.02, 0.32)], 14)
    z = np.linspace(-0.25, 0.24, 17)
    r = np.interp(z, (-0.25, -0.17, 0.0, 0.24), (0.08, 0.135, 0.125, 0.062)) - 0.012 * (np.arange(17) % 2)
    f.lathe(f"cop{j}", [(0.03, z[0]), *zip(r, z), (0.03, z[-1])], 18, crease=60)


def crowned(f):
    """Her hat: a ring of the frame for a brim, with its traveller on it, and a full tube on the spindle in its middle."""
    f.lathe("hair", [(0.05, -0.03), (0.3, -0.04), (0.24, 0.08), (0.05, 0.13)], 26, crease=60)
    f.lathe("steel", [(0.3, -0.05), (0.43, -0.04), (0.45, 0.0), (0.43, 0.05), (0.3, 0.05)], 36, crease=60)
    with f.frame(turn("z", -120), move(0.43, 0, 0.04)):
        f.ring("whorl", 0.07, 0.026, segs=16, thin=8)
    with f.frame(move(0, 0, 0.36), scale(0.98)):
        tube_(f, 0)


def ring_fall(i):
    p = fall(i)
    gone, x, y, z = p["lost"]
    return {**p, "lost": (gone, x, y, max(z, 0.33))}


RING = {
    **STUFFS,
    "bodice": stuff((150, 92, 196), (44, 14, 72), 1.0, 0.45),
    "satin": stuff((150, 92, 196), (44, 14, 72), 1.0, 0.3),
    "hair": stuff((236, 156, 74), (100, 50, 12), 1.0, 0.45),
    "yarn2": stuff((255, 232, 150), (124, 80, 12), 1.0, 0.25, 0.8),
    "yarn3": stuff((255, 194, 58), (120, 66, 6), 1.0, 0.3, 0.8),
    "yarn1": stuff((255, 246, 226), (110, 82, 62), 0.7, 0.2, 0.8),
    "yarnline": stuff((255, 226, 140), (140, 92, 20), 1.0, 0.0, 0.0, True),
    "paper_": stuff((255, 246, 226), (90, 66, 56), 0.7, 0.2),
    "cop0": stuff((226, 54, 62), (84, 8, 18), 1.0, 0.25, 0.8),
    "cop1": stuff((52, 168, 108), (6, 52, 34), 1.0, 0.25, 0.8),
    "cop2": stuff((70, 142, 224), (10, 36, 84), 1.0, 0.25, 0.8),
    "trace0": stuff((250, 120, 110), (110, 20, 24), 0.9, 0.0, 0.0, True),
    "trace1": stuff((130, 226, 160), (16, 90, 50), 0.9, 0.0, 0.0, True),
    "trace2": stuff((140, 196, 255), (20, 60, 120), 0.9, 0.0, 0.0, True),
}
FOES["dancer_ring"] = dict(
    make=functools.partial(dancer, swift, tube_, HANG=functools.partial(hung, n=3, half=0.32, low=0.35, thread=0.55), HAT=crowned),
    clips=dict(idle=idle, hit=hit, strike=strike, fall=ring_fall), room=(168, 26, 70), stuffs=RING, **VIEW)
