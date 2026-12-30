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


def wheel(arm, eye, **pose):
    p = {**REST, **pose}
    if p["sink"] > 0:
        # Lowered until its lowest point is on the floor
        x, y, z = p["hub"]
        low = built(arm, eye, {**p, "hub": (x, y, 0.0)}).mesh()[0][:, 2].min()
        p["hub"] = (x, y, z + (-low - z) * p["sink"])
    return built(arm, eye, p)


def built(arm, eye, p):
    f = Foe()
    right, high = p["nose"]
    face = move(*p["hub"]) @ turn("z", right) @ turn("x", -high) @ UPRIGHT
    with f.frame(face):
        boss(f, p)
        bolts(f, p)
        eye(f, p)
        for k in range(6):
            arm(f, *limb(p, k, face))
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

FOES = {
    "wheel": dict(make=functools.partial(wheel, cast_arm, oil_cup), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(96, 8, 44),
                  stuffs=STUFFS, **VIEW),
}
