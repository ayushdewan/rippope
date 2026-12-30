"""A flywheel that ran away: the hub with six cast arms, and since it has no rim any more it runs on them. Each arm has a knee, a woollen sock and
a boot. The oil cup of the bearing looks out of the middle and is the only part that does not go round.

Like the dancer it is one limb six times over, and it is built as the viewer sees it: x is to the right, the hero is at -x, -y is toward the viewer.
The wheel itself is a sheet of its own (`UPRIGHT`): x right, y up, z out of its face. `wheel(ARM, FACE, **pose)`: the arm with its boot and what is
in the middle can be exchanged.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from bestiary import UPRIGHT
from clock import at, bent
from kit import Foe, aim, curve, move, scale, stuff, turn, unit, v
from steam import facing, wisp
from stevedore import boot
from still import play

VIEW = dict(yaw=-20, raised=8)
SHEET = facing(**VIEW)

HIP, THIGH, SHIN = 0.74, 0.95, 0.86
BOOT = 1.12  # size of a boot
ANKLE = v(0.15, 0, 0.72) * BOOT  # as the boot sees it
TOE = v(-0.85, 0, 0) * BOOT  # what it stands on when the heel comes up
GIVE = 26.0  # degrees that an ankle bends
STEP = 1.1  # where the two boots stand that carry it: so far to the left and to the right
FREE = (0.0, 0.0, 0.0, 0.0)

REST = dict(
    hub=(0.0, 0.0, 2.72),
    nose=(0.0, 0.0),  # where its face looks: degrees to the right, and up
    spin=0.0,  # degrees, counter-clockwise: the way it rolls to the hero
    reach=2.14,  # from the middle to the ankle of a leg that is in the air
    lag=0.0,  # degrees that these legs stay behind
    point=0.0,  # degrees that their toes are stretched
    up=0.0,  # degrees that the upper ones stand out of the wheel, toward its face; the lower ones less
    kick=0.0,  # how much further the leg reaches that is at the hero
    feet=(FREE, FREE, FREE, FREE, (1.0, -STEP, 0.0, 0.0), (1.0, STEP, 0.0, 0.0)),  # 0 in the air .. 1 on the floor; there x, how high, toes up
    lids=0.22,  # 0 open, 1 shut
    slant=0.0,  # the lid pulled down on the side of the hero
    look=(-16.0, -4.0),
    drop=0.0,  # of oil: 0..1 it swells, falls and is gone
    rim=0.0,  # degrees of the strokes that its boots leave in the air; below 0 it turns backward
    dust=(),  # (x, 0..1 of its life, size)
    sink=0.0,  # 1 it lies on the floor with whatever is lowest
)


# ---------------------------------------------------------------------------------------------------------------------
# A leg
# ---------------------------------------------------------------------------------------------------------------------
def way_of(deg):
    a = math.radians(deg)
    return v(math.cos(a), math.sin(a), 0)


def limb(p, k, face):
    """Where leg `k` has its hip, knee and ankle and the frame of its boot, in the sheet of the wheel. `face` is that sheet as the floor sees it."""
    a = p["spin"] + 60.0 * k
    hip = way_of(a) * HIP
    # In the air the boot follows the shin as far as the ankle does not give
    b = a - p["lag"]
    near = max(0.0, math.cos(math.radians(b - 180))) ** 6
    r, e = p["reach"] + p["kick"] * near, math.radians(p["up"] * (0.55 + 0.45 * math.sin(math.radians(b))))
    ankle = way_of(b) * r * math.cos(e) + v(0, 0, 1) * r * math.sin(e)
    fore = way_of(b - 90) + v(0, 0, 0.12)
    on, x, lift, toes = p["feet"][k]

    def shin_of(q):
        """The leg to an ankle at `q`, and which way its shin points, as an angle in the wheel."""
        knee, q = bent(hip, q, THIGH, SHIN, fore)
        d = knee - q
        return knee, q, math.degrees(math.atan2(d[1], d[0]))

    _, ankle, shin = shin_of(ankle)
    bend = (b + 180 - shin + 180) % 360 - 180
    stand = shin + max(-GIVE, min(GIVE, bend)) - p["point"]
    # A leg that comes past below runs on the floor instead of through it
    q = at(face, *ankle)
    low = (ANKLE[2] - q[2]) * (1 - on)
    if low > 0 and abs(p["nose"][1]) < 12:
        ankle = at(np.linalg.inv(face), q[0], q[1], ANKLE[2])
        stand += ((90.0 - stand + 180) % 360 - 180) * min(1.0, low / 0.35)
    if on > 0:
        # On the floor it is flat, toes toward the hero, and stands on its toes when the shin leans too far over it
        floor = np.linalg.inv(face)
        heel = 0.0
        for _ in range(12):
            there = at(floor @ move(x, 0, lift) @ move(*TOE) @ turn("y", toes - heel) @ move(*-TOE), *ANKLE)
            _, _, shin = shin_of(there)
            over = (shin - 90 + 180) % 360 - 180
            heel += 0.5 * (max(0.0, min(70.0, over - GIVE)) - heel)
        ankle = ankle + (there - ankle) * on
        stand += ((90.0 - toes + heel - stand + 180) % 360 - 180) * on
    knee, ankle, _ = shin_of(ankle)
    u = way_of(stand)
    # Legs that stand out of the wheel take their boots with them
    out = unit(u * math.cos(e) - v(0, 0, 1) * math.sin(e)) if on < 1 else u
    m = np.eye(4)
    m[:3, 0], m[:3, 2] = -way_of(stand + 90), out
    m[:3, 1] = np.cross(m[:3, 2], m[:3, 0])
    m[:3, 3] = ankle - m[:3, :3] @ ANKLE
    # The boot that kicks is drawn larger, as it comes at one
    return hip, knee, ankle, m, way_of(b - 90), 1 + 0.45 * near * p["kick"]


def member(f, m):
    """One of a row of six, so that a sixth of a turn looks like none. It is lit as if it hung far above the rest, or it would turn dark
    wherever another leg stands in the light."""
    return f.passing(m, lit=np.linalg.inv(f.at) @ move(0, 0, 60) @ f.at @ m)


def cast_arm(f, hip, knee, ankle, m, side, big=1.0):
    """An arm of a flywheel with a knee in it."""
    n = np.linalg.norm(knee - hip)
    with member(f, aim(hip, knee - hip, up=side)):
        f.lathe("hubiron", [(0.02, -0.2), (0.3, -0.2), (0.3, 0.02), (0.02, 0.02)], 22)
        f.lathe("brass", [(0.05, 0.02), (0.27, 0.02), (0.27, 0.09), (0.05, 0.09)], 22)
        for s in (-1, 1):
            f.rivets("steel", [(0.0, s * 0.215, 0.09)], 0.045)
        with f.frame(scale(1, 0.82, 1)):
            f.lathe("red", [(0.05, 0.09), (0.21, 0.09), (0.165, 0.2), (0.155, 0.4), (0.185, 0.62), (0.17, 0.8), (0.12, n - 0.06), (0.05, n - 0.06)],
                    24, crease=50)
        # The rib that castings have along their arms
        f.tube("red", curve([(0.15, 0, 0.16), (0.17, 0, 0.42), (0.19, 0, 0.64), (0.13, 0, n - 0.1)], 12), 0.05, 10)
    n = np.linalg.norm(ankle - knee)
    with member(f, aim(knee, ankle - knee, up=side)):
        with f.frame(turn("x", 90)):
            f.lathe("brass", [(0.03, -0.19), (0.15, -0.19), (0.19, -0.13), (0.19, 0.13), (0.15, 0.19), (0.03, 0.19)], 22)
            f.lathe("steel", [(0.02, -0.23), (0.08, -0.23), (0.08, 0.23), (0.02, 0.23)], 14)
        # A sock, held by a garter
        z = np.linspace(0.13, n, 8)
        r = np.interp(z, [0.13, 0.4, 0.75, n], [0.155, 0.215, 0.17, 0.15])
        for i in range(7):
            f.lathe(("wool", "wool2")[i % 2], [(r[i], z[i]), ((r[i] + r[i + 1]) / 2 + 0.014, (z[i] + z[i + 1]) / 2), (r[i + 1], z[i + 1])], 22,
                    crease=80)
        f.lathe("red", [(0.1, 0.1), (0.19, 0.11), (0.2, 0.15), (0.19, 0.19), (0.1, 0.2)], 22, crease=60)
    with member(f, m @ move(*ANKLE) @ scale(big) @ move(*-ANKLE) @ scale(BOOT)):
        boot(f, np.eye(4))


# ---------------------------------------------------------------------------------------------------------------------
# The hub and its eye
# ---------------------------------------------------------------------------------------------------------------------
def boss(f, p):
    """The hub: it has been turned on the lathe, so nobody sees it go round but for its bolts."""
    f.lathe("hubiron", [(0.05, -0.5), (0.5, -0.5), (0.56, -0.44), (0.56, -0.3), (0.84, -0.26), (0.88, -0.2), (0.88, 0.2), (0.84, 0.26), (0.7, 0.29),
                        (0.66, 0.36),
                        (0.05, 0.36)], 44, crease=34)
    f.lathe("steel", [(0.84, -0.09), (0.905, -0.09), (0.905, 0.09), (0.84, 0.09)], 44)
    f.rod("steel", (0, 0, -0.62), (0, 0, -0.48), 0.24, segs=20)


def bolts(f, p):
    for k in range(6):
        with f.passing(turn("z", p["spin"] + 60.0 * k + 30), move(0.76, 0, 0.27)):
            f.lathe("steel", [(0.02, 0.0), (0.075, 0.0), (0.075, 0.07), (0.05, 0.09), (0.02, 0.09)], 6, False)


def oil_cup(f, p):
    """The eye: a glass full of oil in a brass cup, with a lid that is hinged at the side."""
    f.lathe("brass", [(0.4, 0.3), (0.64, 0.3), (0.64, 0.42), (0.58, 0.5), (0.5, 0.52), (0.4, 0.5)], 40, crease=34)
    c, r = v(0, 0, 0.36), 0.47
    f.ball("oil", c, r, 32)
    x, y = p["look"]
    with f.frame(move(*c), turn("y", x), turn("x", -y)):
        f.lathe("pupil", [(0.17, r - 0.04), (0.16, r + 0.0), (0.09, r + 0.02), (0.01, r + 0.022)], 24, crease=80)
        with f.frame(move(-0.06, 0.07, r + 0.012)):
            f.lathe("glint", [(0.05, 0.0), (0.045, 0.014), (0.01, 0.018)], 12, crease=80)
    # Two lids, quarter balls that turn about a pin from side to side
    shut = min(max(p["lids"], 0.0), 1.0)
    t = np.linspace(-90, 90, 15)
    shell = [((r + 0.045) * math.cos(math.radians(q)), (r + 0.045) * math.sin(math.radians(q))) for q in t]
    for s, wide, deg in ((1, 105.0, 62 - 88 * shut), (-1, 70.0, 56 - 30 * shut)):
        # z of the lathe runs along the pin; at 0 degrees the edge of the lid is straight ahead
        with f.frame(move(*c), turn("z", p["slant"] if s > 0 else 0.0), turn("x", -s * deg), turn("y", 90)):
            f.lathe("lid", shell, 18, crease=170, arc=(180.0, 180.0 - s * wide))
    for s in (-1, 1):
        f.rod("steel", (s * 0.47, 0, 0.36), (s * 0.6, 0, 0.36), 0.065, segs=12)


def ghost(f, p, face):
    """What the boots draw in the air when it runs fast: for a moment the wheel has its rim back."""
    long, way = abs(p["rim"]), 1 if p["rim"] > 0 else -1
    shown = long > 4
    t = np.linspace(0, 1, 16)
    for k in range(6):
        with f.frame(face), member(f, turn("z", p["spin"] - p["lag"] + 60.0 * k)):
            for off, r, part in ((0.0, 0.055, 1.0), (-0.26, 0.04, 0.7)):
                # The toes trail when it rolls to the hero, the heels when it is thrown back
                a = np.radians(-way * ((21 if way > 0 else 11) + part * long * t))
                far = p["reach"] + 0.62 * BOOT + off
                f.tube("rim", np.stack([far * np.cos(a), far * np.sin(a), 0 * a], 1) if shown else np.outer(t * 1e-3, v(1, 0, 0)),
                       r * np.sin(math.pi * (0.12 + 0.88 * t)) ** 0.8 + 0.002 if shown else 1e-4, 8)


def dripping(f, face, t):
    """A drop of oil from the lower edge of the cup."""
    grown, fallen = min(1.0, t / 0.5), max(0.0, (t - 0.5) / 0.3)
    top = at(face, 0, -0.6, 0.5)
    z = top[2] - (top[2] - 0.05) * min(1.0, fallen) ** 2
    size = grown * (1 if fallen < 1 else max(0.0, 1 - (t - 0.8) / 0.12)) if t > 0 else 0.0
    with f.frame(move(top[0], top[1], z - 0.05 * grown), scale(max(size, 1e-4)), scale(1, 1, 1.0 if fallen < 1 else 0.3)):
        f.lathe("oil", [(0.01, -0.09), (0.055, -0.07), (0.08, -0.02), (0.06, 0.05), (0.025, 0.12), (0.005, 0.17)], 16, crease=80)


def wheel(arm, eye, way=limb, extra=None, **pose):
    """`way` finds the joints of a leg for `arm`; `extra(f, p, face)` adds what belongs to none of them."""
    p = {**REST, **pose}
    if p["sink"] > 0:
        # Lowered until its lowest point is on the floor
        x, y, z = p["hub"]
        low = built(arm, eye, way, None, {**p, "hub": (x, y, 0.0)}).mesh()[0][:, 2].min()
        p["hub"] = (x, y, z + (-low - z) * p["sink"])
    return built(arm, eye, way, extra, p)


def built(arm, eye, way, extra, p):
    f = Foe()
    right, high = p["nose"]
    face = move(*p["hub"]) @ turn("z", right) @ turn("x", -high) @ UPRIGHT
    with f.frame(face):
        boss(f, p)
        bolts(f, p)
        eye(f, p)
        for k in range(6):
            arm(f, *way(p, k, face))
    if extra:
        extra(f, p, face)
    ghost(f, p, face)
    dripping(f, face, p["drop"])
    for i in range(3):
        x, t, size = p["dust"][i] if i < len(p["dust"]) else (0.0, 0.0, 0.0)
        q = v(x, -0.4, 0.2 + 0.35 * t)
        wisp(f, SHEET, q if size else v(0, 0, 2.7), size if 0 < t < 1 else 0.0, 0.08 + 0.5 * t, seed=i + 3, lean=150.0 if x < 0 else 25.0)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def stood(**legs):
    """The feet: those named stand at that place, `k3=(1, x, height, toes up)`; the others are in the air."""
    return tuple(legs.get(f"k{k}", FREE) for k in range(6))


HERE, THERE = (1.0, -STEP, 0.0, 0.0), (1.0, STEP, 0.0, 0.0)


def idle(i):
    """It walks on the spot by one leg out of six. The boot at the back swings up, the other skips from the front to the back, and the next
    comes down where that one stood; so no boot ever slides. That is over quickly, and then it stands still and looks."""
    lead, gone = (0.0, -STEP, 0.0, 0.0), (0.0, STEP + 0.4, 0.8, 0.0)
    done = dict(spin=60.0, feet=stood(k3=HERE, k4=THERE))
    pose = [
        (0, {}), (6, dict(feet=stood(k3=lead, k4=HERE, k5=THERE))),
        (8, dict(hub=(-0.16, 0.0, 2.74), spin=8.0, feet=stood(k3=lead, k4=HERE, k5=(0.9, STEP + 0.15, 0.4, 0.0)))),
        (10, dict(hub=(-0.26, 0.0, 2.58), spin=18.0, feet=stood(k3=lead, k4=HERE, k5=(0.5, STEP + 0.4, 1.0, 0.0)), look=(-16.0, -10.0))),
        (12, dict(hub=(0.0, 0.0, 2.9), spin=42.0, feet=stood(k3=(0.4, -STEP, 0.5, 0.0), k4=(1.0, 0.05, 0.35, 0.0), k5=gone), lag=7.0,
                  look=(-16.0, 4.0))),
        (14, dict(hub=(0.14, 0.0, 2.76), spin=57.0, feet=stood(k3=(1.0, -STEP, 0.2, 0.0), k4=THERE, k5=gone), lag=3.0)),
        (15, dict(hub=(0.08, 0.0, 2.64), spin=61.0, feet=stood(k3=HERE, k4=THERE), lag=-3.0, look=(-16.0, -8.0))),
        (17, done), (24, done),
    ]
    return {**play(i, REST, pose), "drop": i / 24, "lids": {3: 0.6, 4: 1.0, 5: 0.6}.get(i, REST["lids"])}


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    """Frame `i` on the way through `poses`, each a frame number and what differs then from the start."""
    return {**START, **play(i, START, poses, **fixed)}


def hit(i):
    """It is knocked back a whole turn, with its legs drawn in, and lands on the same two boots."""
    up = stood(k4=(0.0, -STEP, 0.4, 0.0), k5=(0.0, STEP, 0.4, 0.0))
    knock = dict(hub=(0.4, 0.0, 3.2), feet=up, reach=1.95, lag=-22.0, lids=0.0, look=(20.0, 14.0))
    tuck = dict(hub=(0.62, 0.0, 3.3), feet=up, reach=1.6, lag=-14.0, lids=0.0, look=(10.0, -20.0))
    open_ = dict(hub=(0.42, 0.0, 3.2), feet=stood(k4=(0.7, -STEP, 0.3, 0.0), k5=(0.7, STEP, 0.3, 0.0)), reach=2.0, lag=-8.0, lids=0.0,
                 look=(-10.0, 10.0))
    land = dict(hub=(0.16, 0.0, 2.45), lag=6.0, lids=0.5, look=(-16.0, -12.0))
    return act(i, [(0, {}), (1, knock), (2, tuck), (3, tuck), (4, open_), (5, land), (6, dict(hub=(0.02, 0.0, 2.8), lag=-3.0)), (7, {})],
               spin=-(0, 40, 120, 202, 272, 325, 354, 360)[i], rim=(0, -18, -34, -34, -26, 0, 0, 0)[i], dust=((-2.1, (i - 4) / 3, 0.4),
                                                                                                              (1.9, (i - 4) / 3,
                                                                                                               0.4)) if i > 4 else ())


def strike(i):
    """It backs up, rolls at the hero and puts one boot after the other into him; then it skips back."""
    air = stood(k4=(0.0, -STEP, 0.2, 0.0), k5=(0.0, STEP, 0.2, 0.0))
    back = dict(hub=(0.5, 0.0, 2.2), lag=-14.0, lids=0.44, slant=12.0, look=(-22.0, -4.0), reach=1.75)
    go = dict(hub=(0.1, 0.0, 3.3), feet=air, lag=16.0, lids=0.35, slant=14.0, look=(-22.0, 0.0), reach=1.7)
    kick = dict(hub=(-0.96, 0.0, 3.05), feet=air, lag=0.0, kick=0.72, lids=0.05, slant=16.0, look=(-24.0, 2.0), reach=1.75)
    again = {**kick, "hub": (-1.0, 0.0, 2.8), "lag": 4.0, "reach": 1.85, "kick": 0.58, "lids": 0.2}
    skip = dict(hub=(-0.45, 0.0, 3.1), feet=stood(k5=(0.4, -STEP, 0.4, 0.0), k0=(0.2, STEP, 0.4, 0.0)), lag=8.0, lids=0.2, slant=6.0, reach=1.9)
    land = dict(hub=(-0.02, 0.0, 2.5), feet=stood(k5=HERE, k0=THERE), lag=-6.0, lids=0.4)
    return act(i, [(0, {}), (3, back), (5, go), (7, kick), (9, again), (11, skip), (12, land), (13, dict(feet=stood(k5=HERE, k0=THERE)))],
               spin=(0, -12, -26, -34, -16, 26, 76, 120, 154, 188, 224, 260, 290, 300)[i], rim=(0, 0, 0, 0, 0, 24, 32, 32, 26, 26, 24, 14, 0, 0)[i],
               dust=((1.7, (i - 3) / 4, 0.55), (0.7, (i - 3) / 4, 0.4)) if 3 < i < 7 else ())


def fall(i):
    """It wobbles like a dropped coin, lower and faster, claps flat on its back and has all its boots in the air."""
    air = stood(k4=(0.0, -STEP, 0.0, 0.0), k5=(0.0, STEP, 0.0, 0.0))
    wide = dict(lids=0.0, feet=air, sink=1.0)
    lean = lambda right, high, **more: {**wide, "nose": (float(right), float(high)), "hub": (-0.7, 2.9 * math.sin(math.radians(max(high, 0))), 2.7),
                                        **more}
    jolt = dict(hub=(0.12, 0.0, 2.9), lids=0.0, look=(4.0, 12.0), lag=-8.0)
    trip = dict(hub=(0.05, 0.7, 2.6), nose=(10.0, -8.0), lids=0.0, look=(-10.0, -16.0),
                feet=stood(k4=(0.6, -STEP, 0.0, 0.0), k5=(0.6, STEP, 0.0, 0.0)), sink=1.0)
    flat = lean(0, 82, reach=2.35, look=(0.0, -20.0))
    curl = lean(0, 66, reach=1.9, up=72.0, look=(6.0, -16.0), lids=0.1)
    end = lean(0, 68, reach=2.0, up=58.0, look=(0.0, -20.0), lids=1.0, lag=3.0)
    return act(i, [(0, {}), (1, jolt), (2, trip), (4, lean(-22, 20, look=(10.0, 0.0))), (5, lean(6, 40, look=(0.0, 14.0))),
                   (6, lean(26, 34, look=(-14.0, 6.0))),
                   (7, lean(2, 56, look=(-4.0, -14.0))), (8, lean(-18, 54, look=(12.0, -4.0))), (9, lean(0, 72, look=(2.0, 12.0))), (10, flat),
                   (12, curl), (13, {**end, "up": 54.0, "lids": 0.3}), (14, {**end, "up": 62.0, "lids": 0.75}), (15, end)],
               spin=(0, -6, 6, 26, 46, 62, 76, 88, 97, 104, 108, 110, 111, 112, 112, 112)[i],
               dust=((-3.3, (i - 9) / 5, 0.48), (2.1, (i - 9) / 5, 0.48), (0.0, (i - 9) / 5, 0.4)) if i > 9 else ())


# ---------------------------------------------------------------------------------------------------------------------
# The bottling wheel: bottles for legs, and it stands on their corks
# ---------------------------------------------------------------------------------------------------------------------
BAR, BOTTLE, CORK = 0.62, 1.86, 0.15  # hip to clip; clip to the middle of the cork's round end; and how round that is
IN = (0.0, 0.0, 0.0)  # a cork: how far it is out of the neck, 0..1 it hangs down on its twine, how much froth comes after it


def peg(p, k, face):
    """As `limb`, for a leg that ends in a stiff bottle: hip, clip, cork and the side it bends to."""
    b = p["spin"] + 60.0 * k - p["lag"]
    hip = way_of(p["spin"] + 60.0 * k) * HIP
    near = max(0.0, math.cos(math.radians(b - 180))) ** 6
    r, e = p["reach"] + 0.8 + p["kick"] * near, math.radians(p["up"] * (0.55 + 0.45 * math.sin(math.radians(b))))
    tip = way_of(b) * r * math.cos(e) + v(0, 0, 1) * r * math.sin(e)
    fore, floor = way_of(b - 90) + v(0, 0, 0.12), np.linalg.inv(face)
    q = at(face, *tip)
    if q[2] < CORK and abs(p["nose"][1]) < 12:
        tip = at(floor, q[0], q[1], CORK)
    on, x, lift, _ = p["feet"][k]
    tip = tip + (at(floor, x, 0, CORK + lift) - tip) * on
    knee, tip = bent(hip, tip, BAR, BOTTLE, fore)
    return hip, knee, tip, way_of(b - 90)


def bottle_arm(f, hip, knee, tip, side):
    n = np.linalg.norm(knee - hip)
    with member(f, aim(hip, knee - hip, up=side)):
        f.lathe("hubiron", [(0.02, -0.2), (0.3, -0.2), (0.3, 0.02), (0.02, 0.02)], 22)
        f.lathe("red", [(0.05, 0.02), (0.24, 0.02), (0.2, 0.12), (0.13, 0.2), (0.12, n - 0.1), (0.05, n - 0.1)], 22, crease=50)
        f.ball("brass", (0, 0, n), 0.2, 20)
    with member(f, aim(knee, tip - knee, up=side)):
        # The clip that holds it by the foot
        f.lathe("brass", [(0.1, 0.06), (0.3, 0.08), (0.45, 0.14), (0.46, 0.3), (0.42, 0.3), (0.4, 0.24)], 30, crease=34)
        glass = [(0.42, 0.9), (0.405, 1.0), (0.33, 1.14), (0.22, 1.27), (0.165, 1.38), (0.145, 1.5), (0.14, 1.62)]
        f.lathe("bottle", [(0.1, 0.18), (0.4, 0.2), (0.42, 0.28), *glass, (0.1, 1.62)], 30, crease=60)
        f.lathe("label", [(0.424, 0.43), (0.432, 0.43), (0.432, 0.86), (0.424, 0.86)], 30)
        for z in (0.45, 0.79):
            f.lathe("red", [(0.434, z), (0.438, z), (0.438, z + 0.045), (0.434, z + 0.045)], 30)
        with f.frame(move(0, -0.43, 0.645), UPRIGHT):
            f.plate("red", [(-0.15, 0), (0, -0.13), (0.15, 0), (0, 0.13)], 0.05)
        f.lathe("bottle", [(0.1, 1.55), (0.19, 1.55), (0.205, 1.6), (0.19, 1.67), (0.1, 1.67)], 22, crease=50)
        f.lathe("hole", [(0.13, 1.675), (0.01, 1.675)], 16)
        # Where the light lies on the glass
        w = v(0.5, -0.88, 0)
        f.tube("gleam", curve([w * (r + 0.004) + v(0, 0, z) for r, z in glass[:4]], 10), [0.012, 0.04, 0.045, 0.03, 0.01], 8)


def star_eye(f, p):
    """The star wheel that holds the bottles apart, the eye, and the tap that is its nose."""
    a = np.radians(np.arange(0, 360, 5.0))
    r = 0.86 + 0.2 * -np.cos(a * 6)
    with f.turning("z", p["spin"]), f.frame(move(0, 0, 0.32)):
        f.plate("brass", np.stack([r * np.cos(a), r * np.sin(a)], 1), 0.1)
    for k in range(6):
        with f.passing(turn("z", p["spin"] + 60.0 * k + 30), move(0.86, 0, 0.37)):
            f.lathe("steel", [(0.02, 0.0), (0.08, 0.0), (0.08, 0.06), (0.05, 0.08), (0.02, 0.08)], 6, False)
    oil_cup(f, p)
    x, y = p["look"]
    with f.frame(move(0, 0, 0.36), turn("y", x), turn("x", -y)):
        f.lathe("iris", [(0.285, 0.36), (0.28, 0.4), (0.15, 0.468), (0.13, 0.462)], 28, crease=80)
    with f.frame(move(0, -0.52, 0.5)):
        f.rod("brass", (0, 0, 0), (0, 0, 0.34), 0.1)
        f.tube("brass", curve([(0, 0.02, 0.3), (0, -0.02, 0.42), (0, -0.12, 0.47), (0, -0.26, 0.47)], 12), [0.1, 0.105, 0.1, 0.12], 16)
        f.rod("brass", (0, 0, 0.34), (0, 0.16, 0.34), 0.05)
        f.rod("red", (-0.2, 0.18, 0.34), (0.2, 0.18, 0.34), 0.055)


def corks(f, p, face):
    """The corks are tied down with twine, so whatever pops comes back. They are apart from the bottles, since they fly on their own."""
    for k in range(6):
        far, hang, froth = p.get("pop", {}).get(k, IN)
        _, knee, tip, side = peg(p, k, face)
        knee, tip, side = at(face, *knee), at(face, *tip), face[:3, :3] @ side
        u = unit(tip - knee)
        mouth = tip - u * 0.19
        out = unit(v(u[0], u[1], 0.0) + v(0, -0.02, 0)) * 0.45
        end = tip + u * far * (1 - hang) + (out * min(1.0, hang * 2) + v(0, 0, -1.25) * hang) * (hang > 0)
        if hang:
            end[1:] = max(end[1], -0.5), max(end[2], CORK)
        lies = unit(u * (1 - hang) + v(0, 0, -1) * hang + v(0.02, 0, 0))
        with member(f, aim(end, lies, up=side)):
            f.lathe("cork", [(0.02, -0.34), (0.125, -0.34), (0.13, -0.2), (0.12, -0.17), (0.165, -0.13), (0.17, 0.0), (0.14, 0.09), (0.08, 0.145),
                (0.01, 0.15)],
                    20, crease=60)
            f.lathe("twine", [(0.1, -0.165), (0.135, -0.165), (0.14, -0.14), (0.1, -0.14)], 16)
        shown = far + hang > 0.02
        a, b = mouth - u * 0.1, end - lies * 0.3
        d = np.linalg.norm(b - a)
        sag = curve([a, a + u * 0.3 * d ** 0.5, b] if hang else [a, (a + b) / 2 + v(0, 0, -0.06 * d), b], 12)
        f.tube("twine", sag if shown else a + (sag - a) * 1e-3, 0.03 if shown else 1e-4, 8)
        gush(f, mouth, u, froth, k)


def gush(f, a, u, long, seed):
    """Froth that shoots out of a neck and falls over."""
    rng = np.random.default_rng(seed + 5)
    shown = long > 0.03
    s = np.linspace(0, 1, 18)
    path = a + np.outer(s * long, u) + np.outer((s * long) ** 2, v(0, 0, -0.16))
    r = (0.1 + 0.2 * np.sin(np.pi * np.minimum(s * 0.62, 1)) + 0.045 * np.sin(s * 17 + seed)) * min(1.0, 0.45 + long / 3)
    f.tube("foam", path if shown else np.outer(s, u) * 1e-3 + a, r if shown else 1e-4, 16)
    for i in range(7):
        x = (0.35, 0.6, 0.8, 0.95, 1.05, 1.0, 1.22)[i]
        q = a + u * x * long + v(0, 0, -0.16) * (x * long) ** 2 + unit(rng.normal(size=3)) * (0.13 + 0.2 * x) * min(1, long)
        f.ball("foam", q if shown else a, (0.17, 0.2, 0.24, 0.26, 0.2, 0.16, 0.1)[i] * min(1.0, 0.45 + long / 3) if shown else 1e-4, 14)


def bottle_hit(i):
    q = (0, 0.2, 0.5, 0.5, 0.25, 0.08, 0, 0)[i]
    return {**hit(i), "pop": {k: (q, 0, 1.3 * q) for k in (0, 2)}}


def bottle_strike(i):
    """The leg that comes past the hero shoots, and then the next one."""
    # Its last frame looks like the first one of the idle, but for the order of the legs
    p = strike(i) if i < 13 else START
    x, y, z = p["hub"]
    far = (0.1, 0.88, 0.65, 0.35, 0.05)  # from the frame before the shot on
    pop = {k: (far[i - n] * q, 0, 0.75 * far[i - n] * q * (i > n)) for k, n, q in ((1, 6, 1.0), (0, 8, 0.8)) if 0 <= i - n < 5}
    # Bottles are longer than boots
    return {**p, "hub": (x + (0, 0, 0, 0, 0, 0.1, 0.4, 0.75, 0.75, 0.75, 0.4, 0.1, 0, 0)[i], y, z), "pop": pop}


def bottle_fall(i):
    """Flat on its back it has been shaken enough: all six go off and froth over, and the corks hang from their necks."""
    out = {}
    for k in range(6):
        t = i - 10 - k % 2 * 0.5
        out[k] = tuple(float(np.interp(t, *q)) for q in (((0, 1, 2, 3), (0, 0.4, 1.3, 1.2)), ((2, 4.2), (0, 1)), ((0, 1, 2, 3, 5), (0, 0.35, 1.0,
            0.7, 0.32))))
    p = fall(i)
    x, y, z = p["hub"]
    # Farther back than with boots, and to the left, or the necks would hang over the edges
    right, back = float(np.interp(i, (1, 2, 6, 9), (0, -0.17, -0.2, -0.42))), float(np.interp(i, (1, 3), (0, 1.6)))
    return {**p, "hub": (x + right, y + back, z), "pop": out}


# ---------------------------------------------------------------------------------------------------------------------
# The wheel of the pattern maker: all of it wood, with its cogs still on, and it runs in clogs
# ---------------------------------------------------------------------------------------------------------------------
def clog(f):
    """A clog that stands where the boot would stand."""
    f.tube("clog", curve([(0.47, 0, 0.3), (0.3, 0, 0.285), (0.05, 0, 0.3), (-0.3, 0, 0.27), (-0.62, 0, 0.235), (-0.86, 0, 0.29), (-1.02, 0, 0.47)],
                         26),
           [0.13, 0.28, 0.3, 0.265, 0.215, 0.13, 0.03], 22, flat=1.0, up=(0, 0, 1))
    f.block("sole", (0.34, 0.44, 0.1), (0.27, 0, 0.05), 0.02)
    f.block("sole", (0.42, 0.46, 0.09), (-0.36, 0, 0.045), 0.02)
    with f.frame(move(0.14, 0, 0.5), turn("y", 8)):
        f.lathe("sole", [(0.21, 0.02), (0.27, 0.0), (0.295, 0.05), (0.27, 0.1), (0.2, 0.1)], 24, crease=50)
    # A band of paint over the instep
    f.tube("red", curve([(-0.24, 0, 0.275), (-0.34, 0, 0.268)], 4), [0.284, 0.276], 22, up=(0, 0, 1), caps=False)
    f.tube("wool", [(0.15, 0, 0.42), (0.15, 0, 0.6), (0.15, 0, 0.74)], [0.18, 0.18, 0.165], 20)


def turned_arm(f, hip, knee, ankle, m, side, big=1.0):
    """A spoke from the lathe, pegged at the knee, a green sock and a clog."""
    n = np.linalg.norm(knee - hip)
    with member(f, aim(hip, knee - hip, up=side)):
        f.lathe("hubiron", [(0.02, -0.2), (0.3, -0.2), (0.3, 0.02), (0.02, 0.02)], 22)
        f.lathe("spoke", [(0.05, 0.02), (0.25, 0.02), (0.25, 0.08), (0.16, 0.12), (0.15, 0.17), (0.21, 0.21), (0.23, 0.33), (0.19, 0.5),
                          (0.13, 0.64), (0.18, 0.68),
                          (0.18, 0.73), (0.12, 0.77), (0.12, n - 0.05), (0.05, n - 0.05)], 24, crease=40)
    n = np.linalg.norm(ankle - knee)
    with member(f, aim(knee, ankle - knee, up=side)):
        with f.frame(turn("x", 90)):
            f.lathe("hubiron", [(0.03, -0.2), (0.16, -0.2), (0.2, -0.13), (0.2, 0.13), (0.16, 0.2), (0.03, 0.2)], 22)
            f.lathe("peg", [(0.02, -0.25), (0.08, -0.25), (0.08, 0.25), (0.02, 0.25)], 14)
        z = np.linspace(0.13, n, 8)
        r = np.interp(z, [0.13, 0.4, 0.75, n], [0.155, 0.215, 0.17, 0.15])
        for i in range(7):
            f.lathe(("wool", "wool2")[i % 2], [(r[i], z[i]), ((r[i] + r[i + 1]) / 2 + 0.014, (z[i] + z[i + 1]) / 2), (r[i + 1], z[i + 1])], 22,
                    crease=80)
        f.lathe("wool2", [(0.1, 0.1), (0.2, 0.11), (0.215, 0.15), (0.2, 0.19), (0.1, 0.2)], 22, crease=60)
    with member(f, m @ move(*ANKLE) @ scale(big) @ move(*-ANKLE) @ scale(BOOT)):
        clog(f)


def cog_eye(f, p):
    """The ring of the mortise wheel behind the legs, six felloes with three cogs in each, and the eye."""
    r, back = 1.2, -0.27
    for k in range(6):
        with f.passing(turn("z", p["spin"] + 60.0 * k + 30)):
            t = np.radians(np.linspace(-29.3, 29.3, 13))
            ring = lambda q, a: [(q * math.cos(x), q * math.sin(x)) for x in a]
            f.plate("felloe", ring(r, t) + ring(r - 0.27, t[::-1]), 0.3, back)
            for a in (-20.0, 0.0, 20.0):
                with f.frame(turn("z", a), move(r, 0, back)):
                    f.plate("cog", [(-0.02, -0.135), (0.13, -0.13), (0.24, -0.1), (0.31, -0.045), (0.31, 0.045), (0.24, 0.1), (0.13, 0.13),
                                    (-0.02, 0.135)], 0.24)
                with f.frame(turn("z", a), move(r - 0.12, 0, back + 0.15)):
                    f.lathe("peg", [(0.05, 0.0), (0.045, 0.03), (0.005, 0.035)], 10)
    oil_cup(f, p)
    x, y = p["look"]
    with f.frame(move(0, 0, 0.36), turn("y", x), turn("x", -y)):
        f.lathe("iris", [(0.285, 0.36), (0.28, 0.4), (0.15, 0.468), (0.13, 0.462)], 28, crease=80)


STUFFS = dict(
    hubiron=stuff((116, 134, 172), (22, 26, 46), 1.0, 0.5),
    red=stuff((222, 74, 56), (78, 12, 14), 1.0, 0.42),
    rim=stuff((255, 236, 196), (120, 92, 76), 0.7, 0.0, 0.0, True),
    wool=stuff((255, 238, 204), (96, 64, 40), 0.8, 0.2, 0.8),
    wool2=stuff((92, 142, 196), (18, 34, 70), 1.0, 0.35, 0.8),
    boot=stuff((186, 116, 66), (60, 28, 12), 1.0, 0.5),
    leather2=stuff((132, 80, 52), (44, 20, 12), 1.0, 0.5),
    sole=stuff((240, 204, 146), (88, 52, 22), 1.0, 0.35),
    twine=stuff((255, 226, 160), (96, 58, 24), 0.9, 0.1, 0.7),
    oil=stuff((255, 212, 84), (130, 66, 4), 1.0, 0.1, 0.9, True),
    pupil=stuff((40, 26, 34), (18, 10, 16), 1.0, 0.0, 0.6),
    glint=stuff((255, 252, 240), (255, 252, 240), 0.3, 0.0, 0.0, True),
    lid=stuff((214, 128, 58), (80, 34, 8), 1.0, 0.45),
)
BOTTLED = STUFFS | dict(
    hubiron=stuff((74, 122, 104), (12, 36, 34), 1.0, 0.5),
    bottle=stuff((92, 176, 92), (10, 50, 26), 1.0, 0.42),
    gleam=stuff((214, 250, 190), (120, 190, 110), 0.8, 0.0, 0.0),
    label=stuff((255, 240, 206), (104, 66, 34), 0.8, 0.12, 0.8),
    cork=stuff((232, 178, 112), (92, 50, 20), 1.0, 0.35),
    foam=stuff((255, 248, 226), (128, 96, 66), 0.6, 0.12, 0.8),
    oil=stuff((255, 246, 224), (110, 78, 48), 0.8, 0.12, 0.9),
    iris=stuff((248, 168, 44), (120, 56, 4), 1.0, 0.1, 0.8),
    lid=stuff((226, 150, 58), (84, 40, 8), 1.0, 0.45),
)

def clog_strike(i):
    """A clog is thicker than a boot, and at the kick its sole would lie on the edge of the sheet."""
    p = strike(i)
    x, y, z = p["hub"]
    return {**p, "hub": (x + 0.12 * (i == 7), y, z)}


TIMBER = STUFFS | dict(
    hubiron=stuff((216, 146, 84), (76, 36, 14), 1.0, 0.55),
    brass=stuff((240, 190, 104), (96, 54, 14), 1.0, 0.46),
    steel=stuff((150, 90, 58), (54, 26, 14), 1.0, 0.5),
    spoke=stuff((255, 216, 136), (100, 60, 20), 1.0, 0.42),
    felloe=stuff((226, 166, 100), (82, 44, 18), 1.0, 0.55),
    cog=stuff((255, 150, 92), (108, 34, 12), 1.0, 0.4),
    peg=stuff((112, 64, 44), (40, 18, 12), 1.0, 0.4),
    wool=stuff((255, 240, 206), (84, 74, 40), 0.8, 0.2, 0.8),
    wool2=stuff((92, 168, 88), (16, 56, 26), 1.0, 0.35, 0.8),
    clog=stuff((255, 222, 138), (104, 64, 18), 1.0, 0.4),
    sole=stuff((196, 132, 78), (70, 36, 14), 1.0, 0.45),
    oil=stuff((255, 246, 224), (110, 78, 48), 0.8, 0.12, 0.9),
    iris=stuff((112, 186, 80), (20, 66, 20), 1.0, 0.1, 0.8),
    lid=stuff((206, 128, 70), (74, 34, 12), 1.0, 0.5),
)

FOES = {
    "wheel": dict(make=functools.partial(wheel, cast_arm, oil_cup), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(96, 8, 44),
                  stuffs=STUFFS, **VIEW),
    "wheel_bottle": dict(make=functools.partial(wheel, bottle_arm, star_eye, peg, corks),
                         clips=dict(idle=idle, hit=bottle_hit, strike=bottle_strike, fall=bottle_fall), room=(96, 8, 44), stuffs=BOTTLED, **VIEW),
    "wheel_wood": dict(make=functools.partial(wheel, turned_arm, cog_eye), clips=dict(idle=idle, hit=hit, strike=clog_strike, fall=fall),
                       room=(96, 8, 44), stuffs=TIMBER, **VIEW),
}
