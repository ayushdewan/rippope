"""The treadle lathe, awake: a machine that has worked for so long that it has become its own craftsman. The iron bed with its two ways is his bent
back, the trestle his legs, with one foot on the treadle, and the flywheel his belly. His fists are headstock and tailstock and the work spins
between them. The dead centre is his nose, the cone pulley his cap, and the shavings of all those years are his beard.

Three things can be exchanged, and each is a function: `turner(BELLY, WORK, ABOVE, **pose)`. `flywheel` hangs at the hips and drives the cord,
`baluster` sits in the jaws of the tail fist, and `nothing` is over his head, where the pole lathe will have its ash pole. A fourth, `crown`, is what
stands on his head. The Wheel Cutter has `dividing_plate`, `cut_wheels` and `wheel_cap`, the Wheelwright `driving_wheel` and `chimney`. He holds his
work another way, and each clip takes the pose that it starts from.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from bestiary import UPRIGHT, joint
from clock import at, bent, disc, turned
from kit import TAU, Foe, about, aim, curve, frames, move, scale, stuff, turn, unit, v
from still import play

VIEW = dict(yaw=30, raised=8)

# Hips: everything that hangs on the top of the trestle is measured from here, the floor is z = 0.
HIPS = (0.42, 2.5)
WHEEL, RIM = (-0.5, -0.78, -1.32), 0.95  # the middle of the flywheel as the hips see it, and its radius
CRANK, PITMAN, HITCH = 0.15, 0.85, 1.6  # throw, length of the rod, and how far from its hinge the treadle is pulled
HINGE = (1.5, 0.2)
SHOULDER = (-0.2, 0.74, 1.5)  # as the bed sees it
UPPER, FORE = (1.05, 0.92), (1.72, 1.58)  # the near arm and the far one, which has to reach further
THIGH, SHIN, TIMBER = 1.3, 1.3, 1.3
JAW, LONG = 0.46, 1.86  # from the middle of a fist to the end of the work, and how long the work is
SPAN = 2 * JAW + LONG

REST = dict(
    hips=(0.0, 0.0, 0.0),  # how far they are from where they stand, and degrees toward the hero
    feet=((0.0, 0.0), (0.0, 0.0), (0.0, 0.0)),  # near hind, far fore, far hind: how far slid along the floor, and lifted
    step=(0.0, -1.5, -0.4, 0.0, 0.0),  # the working foot: 0 on the treadle, 1 off it, then where the ankle is over the floor and the toe up
    wheel=0.0,  # degrees, counter-clockwise as seen
    loose=(0.0, 0.0, 0.0),  # the wheel out of its bearings: how far it has rolled, 0..1 on its way down to the floor, and degrees that it lies down
    cord=0.0,  # 0 tight, 1 off the wheel
    lean=0.0,  # of the bed, toward the hero
    twist=0.0,
    near=(0.2, -1.38, 2.88),  # the headstock fist
    line=(-6.0, 23.0),  # where its spindle points: degrees up, and away from the viewer
    far=(0.0, 0.0, 0.0),  # the tailstock fist, from where it has the work between both
    # Where it points the work, from pointing it at the other fist: degrees up, away from the viewer, and how far around it the wrist is
    club=(0.0, 0.0, 0.0),
    elbow=(-0.55, 0.5, 1.0),  # where the far elbow goes
    reach=FORE,  # how long the far arm is
    spindle=0.0,  # degrees of the headstock
    spun=0.0,  # and of the work
    tail=0.0,  # the handwheel
    head=(0.0, 0.0),  # out of its place, x and z
    look=12.0,  # the head turned to the viewer
    nod=8.0,
    tilt=0.0,
    hat=(0.0, 0.0),  # how high it hops, and degrees that it slips over the eyes
    specs=(0.0, 0.0),  # how high the spectacles jump, and degrees they tip
    lids=0.3,  # 0 open, 1 shut
    brow=0.0,
    gouge=(0.0, 0.0, 0.0, 0.0),  # behind the ear; or off through the air, and turned
    beard=(4.0, 0.0, 0.0),  # degrees toward the hero at the root, more at the tips, and toward the viewer
    chip=0.0,  # a shaving on its way from the work to the floor
    burst=(0.0, 0.0, 0.0, 0.0),  # splinters at a blow: 0..1 how far they have flown, and from where
)


def way(up, off):
    """A direction: 0 is toward the hero, `up` degrees above level and `off` degrees away from the viewer."""
    a, b = math.radians(up), math.radians(off)
    return v(-math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a))


def grasp(up, off):
    """The frame of the far fist whose work points that way. Held by the way it goes round and not by what is up, so that it can be swung over
    his head."""
    m = np.eye(4)
    m[:3, 0], m[:3, 2] = way(up + 90, off), way(up, off)
    m[:3, 1] = np.cross(m[:3, 2], m[:3, 0])
    return m


# ---------------------------------------------------------------------------------------------------------------------
# Shavings
# ---------------------------------------------------------------------------------------------------------------------
def ringlet(f, axis, r, turns, wide=0.15, phase=0.0, mat="shaving", t=0.022, hand=1):
    """A shaving: a ribbon wound around the way `axis`, `r` its radius at the root and at the tip, `hand` the way it is wound."""
    n = int(turns * 14) + 1
    c = curve(axis, n)
    m = frames(c)
    u = np.linspace(0, 1, n)
    a = phase + hand * u * turns * TAU
    q = (r[0] + (r[1] - r[0]) * u)
    pts = [c[i] + q[i] * (math.cos(a[i]) * m[i][:3, 0] + math.sin(a[i]) * m[i][:3, 1]) for i in range(n)]
    f.ribbon(mat, pts, [wide * 0.8, wide, wide, wide * 0.85, wide * 0.3], t, side=[m[i][:3, 2] for i in range(n)])


def hanging(root, out, long, swing, spread, floor=0.12, n=10):
    """The way of a lock of the beard: from `root` a little `out`ward, then down, and along the floor when it gets there."""
    a, b, side = swing
    p, pts = np.array(root, float), [np.array(root, float)]
    for i in range(1, n + 1):
        u = i / n
        t, s = math.radians(a + b * u), math.radians(side * u)
        d = v(-math.sin(t) * math.cos(s), -math.sin(s), -math.cos(t) * math.cos(s)) + out * 0.9 * max(0.0, 1 - 2.2 * u)
        q = p + unit(d) * long / n
        if q[2] < floor:
            gone = min(p[2], floor + long) - max(q[2], -long)
            q = v(q[0], q[1], floor) + spread * max(gone * 0.6, 0.0)
        p = q
        pts.append(p)
    return pts


def lock(f, way, side, wide, curl=0.13, rounds=1.2, toward=(-1, 0, 0), bend=0.05, phase=0.0, n=20):
    """A lock of the beard: a long shaving that waves a little and rolls up at its end, `toward` the side it rolls to."""
    p = curve(way, n)
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    toward = np.array(toward, float)
    out = toward - d * (d @ toward)[:, None]
    out /= np.maximum(np.linalg.norm(out, axis=1), 1e-6)[:, None]
    u = np.linspace(0, 1, n)[:, None]
    p = p + out * bend * np.sin(u * 9 + phase) * np.minimum(1, 4 * u)
    t, o = d[-1], out[-1]
    a = np.linspace(0, rounds * TAU, 18)[1:]
    r = curl * (1 - 0.62 * a / a[-1])
    roll = p[-1] + o * curl + (np.sin(a) * r)[:, None] * t - (np.cos(a) * r)[:, None] * o
    f.ribbon("shaving", np.vstack([p, roll]), [wide * 0.75, wide, wide * 1.05, wide * 0.95, wide * 0.8, wide * 0.7], 0.022, side=side)


# How the beard hangs around the chin: angle from straight ahead, how long, how far out and how low it starts, how thick a ringlet is
LOCKS = [(80, 0.66, 0.42, -0.1, 0.12), (-74, 0.68, 0.42, -0.1, 0.12), (54, 1.0, 0.42, -0.24, 0.14), (-50, 0.98, 0.42, -0.24, 0.14),
         (22, 1.45, 0.38, -0.34, 0.15), (-20, 1.6, 0.38, -0.34, 0.15),
         (62, 0.5, 0.54, -0.1, 0.11), (-60, 0.46, 0.54, -0.1, 0.11), (38, 0.76, 0.56, -0.2, 0.13), (-36, 0.72, 0.56, -0.2, 0.13), (2, 1.1, 0.56,
             -0.24, 0.14)]


# ---------------------------------------------------------------------------------------------------------------------
# What can be exchanged
# ---------------------------------------------------------------------------------------------------------------------
def flywheel(f, p, axle, pulley):
    """The belly. `axle` is the frame of the wheel, a sheet that faces the viewer; the cord goes from its rim to the `pulley` of the near fist."""
    with f.frame(axle), f.spinning("z", p["wheel"]):
        r = RIM
        # A rim with a groove for the cord, bright where it has been turned
        f.lathe("iron", [(r - 0.2, -0.11), (r - 0.03, -0.11), (r - 0.03, -0.05), (r - 0.08, 0.0), (r - 0.03, 0.05), (r - 0.03, 0.11),
                         (r - 0.2, 0.11), (r - 0.2, -0.11)], 48, crease=30)
        for z in (-0.085, 0.085):
            f.lathe("steel", [(r - 0.03, z - 0.035), (r + 0.02, z - 0.035), (r + 0.02, z + 0.035), (r - 0.03, z + 0.035)], 48)
        # Five bowed spokes, as castings have them so that they do not crack
        for k in range(5):
            with f.frame(turn("z", 72 * k + 10)):
                f.tube("iron", curve([(0.12, 0, 0), (0.4, 0.1, 0), (0.62, 0.07, 0), (r - 0.16, -0.05, 0)], 12), [0.085, 0.055, 0.06, 0.085], 12,
                       flat=0.8, up=(0, 0, 1))
        # A weight that carries the foot over the dead point
        a = [(0.8 * math.cos(t), 0.8 * math.sin(t)) for t in np.radians(np.linspace(196, 260, 9))]
        b = [(0.56 * math.cos(t), 0.56 * math.sin(t)) for t in np.radians(np.linspace(255, 201, 9))]
        f.plate("lake", a + b, 0.17)
        f.lathe("brass", [(0.05, -0.16), (0.2, -0.16), (0.2, 0.12), (0.15, 0.17), (0.05, 0.17)], 24)
        # Axle and crank
        f.rod("steel", (0, 0, -0.62), (0, 0, 0.2), 0.075, segs=14)
        f.plate("steel", [(-0.1, -0.11), (CRANK, -0.1), (CRANK + 0.1, 0), (CRANK, 0.1), (-0.1, 0.11), (-0.14, 0)], 0.07, 0.205)
        f.rod("steel", (CRANK, 0, 0.2), (CRANK, 0, 0.36), 0.05, segs=12)
    gut(f, p, axle, pulley)


def gut(f, p, axle, pulley):
    """The cord: around the wheel, up to the pulley of the headstock, over it and down again. Off the wheel it hangs over the pulley."""
    r0, r1 = RIM - 0.035, 0.235
    back = np.linalg.inv(axle)
    c, a = pulley[:3, 3], pulley[:3, 2]
    e = unit(np.cross(a, c - axle[:3, 3])) * r1
    ends, tight = [], []
    for s in (1, -1):
        q = at(back, *(c + s * e))
        far, psi = math.hypot(q[0], q[1]), math.atan2(q[1], q[0])
        ends.append(psi + s * math.acos(min(r0 / max(far, r0), 1.0)))
    first, last = ends
    last += TAU if last < first else 0.0
    last += TAU if last - first < math.pi else 0.0
    up = unit(c - axle[:3, 3])
    over = lambda t: c + e * math.cos(t) + up * r1 * math.sin(t)
    tight += [over(t) for t in np.linspace(math.pi / 2, 0, 7)]
    start, end = (at(axle, r0 * math.cos(t), r0 * math.sin(t), 0) for t in (first, last))
    tight += [c + e + (start - c - e) * u for u in np.linspace(0, 1, 9)[1:-1]]
    tight += [at(axle, r0 * math.cos(t), r0 * math.sin(t), 0) for t in np.linspace(first, last, 41)]
    tight += [end + (c - e - end) * u for u in np.linspace(0, 1, 9)[1:-1]]
    tight += [over(t) for t in np.linspace(math.pi, math.pi / 2, 7)]
    tight = np.array(tight)
    # Slack: two strands down from the pulley, and what is left over lies about on the floor
    slack, n = [], len(tight)
    for i in range(n):
        u = i / (n - 1)
        s = 1 if u < 0.5 else -1
        run = max(0.0, (u if u < 0.5 else 1 - u) * 7.2 - 0.35)
        top = c + s * e if run > 0 else over(math.pi / 2 - s * math.pi / 2 * min(1.0, (u if u < 0.5 else 1 - u) * 7.2 / 0.35))
        z = top[2] - run
        rest = max(0.0, 0.05 - z)
        slack.append(v(top[0] - 0.55 * rest, top[1] - s * 0.05 - 0.22 * math.sin(rest * 3.4) * s, max(z, 0.05)))
    k = p["cord"]
    f.tube("gut", tight + (np.array(slack) - tight) * k, 0.038, 8, caps=False)


def baluster(f, p):
    """The work, along z from the jaws of the tail fist: a baluster with a heavy vase, and bark still on one side of it."""
    vase = [(0.15, 0.5), (0.2, 0.62), (0.3, 0.84), (0.4, 1.1), (0.43, 1.27), (0.4, 1.42), (0.28, 1.56)]
    f.lathe("ash", [(0.05, 0), (0.13, 0), (0.13, 0.09), (0.24, 0.1), (0.24, 0.17), (0.16, 0.19), (0.14, 0.26), (0.16, 0.33), (0.25, 0.36),
                    (0.28, 0.41), (0.25, 0.46), *vase,
                    (0.18, 1.6), (0.18, 1.64), (0.27, 1.67), (0.29, 1.71), (0.27, 1.75), (0.13, 1.77), (0.13, LONG), (0.05, LONG)], 32, crease=34)
    # Bark, in strips that end where the gouge has left them
    for k, (lo, hi) in enumerate(((3, 11), (1, 13), (2, 15), (0, 14), (2, 16), (3, 12), (5, 13))):
        z = np.linspace(vase[0][1], vase[-1][1], 18)
        r = np.interp(z, [q[1] for q in vase], [q[0] for q in vase])
        f.lathe("bark", [(a + 0.014, b) for a, b in zip(r[lo:hi + 1], z[lo:hi + 1])], 3, arc=(17 * k, 17 * k + 17.5))


def nothing(f, p, bed, hips):
    """Over his head there is only his cap."""


def drilled(f, mat, rings, z, size, segs=8):
    """Rows of holes in a disc, `rings` are (radius, how many). All of them are one solid, there are too many for one each."""
    pts, tris = [], []
    round_ = [v(math.cos(t), math.sin(t), 0) * size for t in np.arange(segs) * TAU / segs]
    for r, n in rings:
        for t in np.arange(n) * TAU / n:
            c, m = v(r * math.cos(t), r * math.sin(t), z), len(pts)
            pts += [c, *(c + q for q in round_)]
            tris += [(m, m + 1 + j, m + 1 + (j + 1) % segs) for j in range(segs)]
    f.add(mat, pts, tris)


def dividing_plate(f, p, axle, pulley):
    """The belly of the wheel cutter: a brass plate with rings of holes that count the teeth, and the index whose pin finds them."""
    with f.frame(axle), f.spinning("z", p["wheel"]):
        r = RIM
        f.lathe("steel", [(r - 0.2, -0.13), (r + 0.0, -0.13), (r + 0.0, -0.06), (r - 0.06, 0.0), (r - 0.06, 0.03), (r - 0.2, 0.03)], 48, crease=30)
        f.lathe("plate", [(0.1, 0.02), (r + 0.02, 0.02), (r + 0.02, 0.1), (r - 0.02, 0.125), (0.1, 0.125)], 48, crease=30)
        # No number of holes may fit into the 30 degrees of a frame, or that ring would seem to stand still
        drilled(f, "hole", ((r - 0.09, 34), (r - 0.225, 29)), 0.13, 0.043)
        drilled(f, "hole", ((r - 0.49, 19),), 0.13, 0.043)
        f.lathe("steel", [(r - 0.39, 0.12), (r - 0.325, 0.12), (r - 0.325, 0.142), (r - 0.39, 0.142)], 40)
        # The weight that carries the foot over the dead point
        a = [(0.36 * math.cos(t), 0.36 * math.sin(t)) for t in np.radians(np.linspace(168, 290, 12))]
        f.plate("lake", [*a, (0.05, -0.08), (-0.08, 0.02)], 0.05, 0.15)
        f.lathe("brass", [(0.05, -0.16), (0.2, -0.16), (0.2, 0.15), (0.15, 0.19), (0.05, 0.19)], 24)
        # Axle and crank
        f.rod("steel", (0, 0, -0.62), (0, 0, 0.2), 0.075, segs=14)
        f.plate("steel", [(-0.1, -0.11), (CRANK, -0.1), (CRANK + 0.1, 0), (CRANK, 0.1), (-0.1, 0.11), (-0.14, 0)], 0.07, 0.225)
        f.rod("steel", (CRANK, 0, 0.2), (CRANK, 0, 0.36), 0.05, segs=12)
    # The index hangs where the hanger of the wheel hangs, and folds with it
    x, z, tilt = p["hips"]
    fold = min(1.0, max(0.0, -z / 1.2))
    a, b, c = WHEEL
    with f.frame(move(HIPS[0] + x, 0, HIPS[1] + z), turn("y", -tilt), about((a + 0.1, 0, -0.12), "y", -84 * fold), move(a, b, c), UPRIGHT):
        f.tube("steel", curve([(0.62, 1.22, -0.2), (0.62, 1.2, 0.1), (0.6, 1.08, 0.23), (0.5, 0.82, 0.24), (0.4, 0.6, 0.23)], 18),
               [0.07, 0.07, 0.085, 0.075, 0.06], 12,
               flat=0.6)
        with f.frame(move(0.4, 0.6, 0)):
            f.lathe("brass", [(0.03, 0.13), (0.05, 0.16), (0.12, 0.17), (0.12, 0.3), (0.06, 0.32), (0.05, 0.4)], 18)
            f.ball("lake", (0, 0, 0.45), 0.1, 16)
    gut(f, p, axle, pulley)


def daylight(f, line):
    """The work keeps the light that it has at rest, with the spindle along `line`. Swung at the hero it would have it from below, and metal is
    black then; so it is lit the way it points now, and out in front of him, where he throws no shade on it."""
    back = grasp(-line[0], line[1] + 180).T
    f.carry.lit = back @ f.carry.at
    f.carry.lit[:3, 3] = back[:3, :3] @ v(-2, -2, 2)


def cut_wheels(f, p):
    """What he has cut today, still on the arbor. Every frame of the idle clip turns it by 45 degrees, and wheels with these numbers of teeth seem
    to move on by a quarter of one."""
    daylight(f, REST["line"])
    f.lathe("steel", [(0.05, 0), (0.13, 0), (0.13, LONG), (0.05, LONG)], 18)
    for z, r in ((0.2, 0.24), (1.66, 0.25)):
        f.lathe("steel", [(0.1, z - 0.07), (r, z - 0.07), (r, z + 0.07), (0.1, z + 0.07)], 6, False)
    for mat, z, r, t, n in (("steel", 0.46, 0.29, 0.3, 10), ("plate", 0.77, 0.45, 0.15, 18), ("brass", 1.0, 0.36, 0.14, 10),
                            ("plate", 1.25, 0.58, 0.18, 18),
                            ("steel", 1.48, 0.4, 0.13, 10)):
        with f.frame(move(0, 0, z)):
            f.gear(mat, r, t, n, 0, tooth=0.17 if n > 10 else 0.24, hub=0.4)


def driving_wheel(f, p):
    """A wheel of a locomotive on its axle. Ten spokes: 45 degrees in a frame move them on by a quarter of the way to the next."""
    daylight(f, WHEELED["line"])
    f.lathe("steel", [(0.05, 0), (0.13, 0), (0.13, 0.3), (0.17, 0.32), (0.17, 0.62), (0.12, 0.64), (0.12, 1.5), (0.17, 1.52), (0.17, 1.66),
                      (0.13, 1.68), (0.13, LONG),
                      (0.05, LONG)], 20, crease=30)
    # Its flange is on the side that looks at him, crank and balance weight on the one that is seen
    with f.frame(move(0, 0, 0.98), turn("y", 180)):
        r = 0.8
        f.lathe("tyre", [(r - 0.13, -0.13), (r + 0.05, -0.13), (r + 0.05, -0.08), (r, -0.05), (r - 0.01, 0.12), (r - 0.13, 0.12), (r - 0.13, -0.13)],
                48, crease=30)
        f.lathe("red", [(r - 0.21, -0.09), (r - 0.13, -0.09), (r - 0.13, 0.09), (r - 0.21, 0.09), (r - 0.21, -0.09)], 40, crease=30)
        for k in range(10):
            with f.frame(turn("z", 36 * k)):
                f.beam("red", (0.16, 0, 0), (r - 0.19, 0, 0), 0.1, 0.1, up=(0, 0, 1), bevel=0.02, taper=0.8)
        a = [((r - 0.15) * math.cos(t), (r - 0.15) * math.sin(t)) for t in np.radians(np.linspace(-46, 46, 11))]
        f.plate("red", [*a, (0.36, 0.33), (0.4, 0.0), (0.36, -0.33)], 0.14)
        f.lathe("red", [(0.1, -0.16), (0.24, -0.16), (0.24, 0.13), (0.1, 0.13)], 26, crease=30)
        f.plate("red", [(0.16, -0.17), (0.16, 0.17), (-0.34, 0.14), (-0.44, 0.07), (-0.44, -0.07), (-0.34, -0.14)], 0.13, 0.09)
        f.lathe("tyre", [(0.05, 0.12), (0.15, 0.12), (0.15, 0.2), (0.05, 0.2)], 20)
        f.rod("tyre", (-0.32, 0, 0.1), (-0.32, 0, 0.36), 0.075, segs=14)


def chimney(f):
    """For the Wheelwright: the chimney of an engine, with its copper cap."""
    f.lathe("press", [(0.05, -0.04), (0.64, -0.04), (0.66, 0.02), (0.54, 0.09), (0.42, 0.2), (0.37, 0.36), (0.38, 0.6), (0.05, 0.6)], 36, crease=40)
    f.lathe("red", [(0.4, 0.2), (0.44, 0.21), (0.41, 0.32), (0.36, 0.33)], 36)
    f.lathe("copper", [(0.35, 0.53), (0.4, 0.55), (0.52, 0.64), (0.53, 0.7), (0.47, 0.72), (0.4, 0.7), (0.35, 0.65)], 36, crease=50)
    f.lathe("hole", [(0.41, 0.69), (0.02, 0.69)], 24)


def wheel_cap(f):
    """Three wheels of his own on one another, and the cord for a hatband."""
    for mat, z, r, t, n in (("steel", 0.13, 0.7, 0.2, 22), ("plate", 0.36, 0.53, 0.18, 16), ("steel", 0.57, 0.37, 0.17, 11)):
        with f.frame(move(0, 0, z)):
            f.gear(mat, r, t, n, 0, tooth=0.15, hub=0.5)
    f.lathe("lake", [(0.05, -0.04), (0.6, -0.04), (0.62, 0.0), (0.6, 0.05), (0.05, 0.05)], 36)
    f.lathe("brass", [(0.02, 0.6), (0.12, 0.6), (0.12, 0.78), (0.06, 0.84), (0.02, 0.84)], 14)


# ---------------------------------------------------------------------------------------------------------------------
# Trestle and treadle
# ---------------------------------------------------------------------------------------------------------------------
def trestle_leg(f, top, foot, bow):
    """Two squared timbers with an iron hinge between them, so that the trestle can be folded; and so can he."""
    knee, foot = bent(top, foot, TIMBER, TIMBER, bow)
    for a, b, w in ((top, knee, 0.24), (foot, knee, 0.21)):
        f.beam("oak", a, b, w, 0.22, up=(0, 1, 0), bevel=0.03)
    d, e = unit(top - knee), unit(foot - knee)
    f.beam("iron", knee, knee + d * 0.26, 0.17, 0.27, up=(0, 1, 0), bevel=0.02)
    f.beam("iron", knee, knee + e * 0.26, 0.17, 0.27, up=(0, 1, 0), bevel=0.02)
    joint(f, knee, 0.13, 1.5, "steel", "brass")
    f.beam("iron", foot - e * 0.2, foot + e * 0.02, 0.27, 0.28, up=(0, 1, 0), bevel=0.03)


def clog(f, ankle, pitch):
    """The working leg ends in a wooden shoe."""
    with f.frame(move(*ankle), turn("y", pitch), aim((0, 0, 0), (-1, 0, 0), up=(0, 0, 1))):  # z along the shoe, x up
        f.tube("mahogany", curve([(-0.08, 0, -0.27), (-0.1, 0, -0.05), (-0.14, 0, 0.2), (-0.13, 0, 0.42), (-0.02, 0, 0.58)], 16),
               [0.13, 0.19, 0.18, 0.15, 0.04], 18, flat=0.85, up=(1, 0, 0))
        f.block("bark", (0.09, 0.27, 0.2), (-0.26, 0, -0.14), 0.02)
        f.block("bark", (0.08, 0.27, 0.2), (-0.27, 0, 0.24), 0.02)


def turned_leg(f, hip, ankle):
    """The leg that works: a pair of balusters, turned by himself."""
    knee, ankle = bent(hip, ankle, THIGH, SHIN, v(-1, 0, 0.45))
    turned(f, "oak", hip, knee, [(0.15, 0), (0.23, 0.1), (0.25, 0.28), (0.16, 0.66), (0.15, 0.72), (0.22, 0.75), (0.22, 0.81), (0.14, 0.84),
                                 (0.14, 1)], 20)
    f.ball("oak", hip, 0.23, 18)
    turned(f, "oak", knee, ankle, [(0.13, 0), (0.13, 0.12), (0.2, 0.15), (0.2, 0.2), (0.14, 0.23), (0.19, 0.4), (0.17, 0.52), (0.1, 0.84),
                                   (0.14, 0.87), (0.14, 0.93), (0.1, 1)], 20)
    joint(f, knee, 0.19)
    return ankle


def underframe(f, p, hips, pin):
    """Legs, treadle and the rod that couples the treadle to the wheel. `pin` is where the crank has its pin."""
    (nx, nz), (fx, fz), (hx, hz) = p["feet"]
    tops = [at(hips, 0.42, -0.42, -0.06), at(hips, -0.3, 0.5, -0.06), at(hips, 0.42, 0.5, -0.06)]
    feet = [v(1.6 + nx, -0.5, nz + 0.02), v(-0.72 + fx, 0.66, fz + 0.02), v(1.6 + hx, 0.66, hz + 0.02)]
    fold = min(1.0, max(0.0, -p["hips"][1] / 1.2))  # their knees go out to the sides then
    for top, foot, bow, wide in zip(tops, feet, (v(1, 0, 0.5), v(-1, 0, 0.5), v(1, 0, 0.5)), (v(0.5, 0.8, 0.6), v(-0.4, 0.6, 1), v(0.2, 0.6, 1))):
        trestle_leg(f, top, foot, bow + (wide - bow) * fold)
    # The treadle turns on a bar between the hind feet. Where it stands follows from the crank, or it lies on the floor when that is gone.
    x, z = HINGE
    x += nx
    f.rod("steel", (x, -1.2, z + nz), (x, 0.72, z + hz), 0.05, segs=12)
    hinge = v(x, 0, z + nz)
    pull, _ = bent(hinge, v(pin[0], 0, pin[2]), HITCH, PITMAN, v(0, 0, -1))
    free = min(1.0, p["loose"][1] * 2)
    deg = math.degrees(math.asin(max(-0.05, min(1.0, (pull[2] - hinge[2]) / HITCH)))) * (1 - free) - 1.0 * free
    board = move(*hinge) @ turn("y", deg)
    with f.frame(board):
        for y, w in ((-1.08, 0.13), (0.24, 0.13)):
            f.block("oak", (3.08, w, 0.15), (-1.46, y, 0), 0.025)
        f.block("oak", (0.62, 1.62, 0.09), (-2.74, -0.42, 0.11), 0.025)
        f.block("oak", (0.16, 1.3, 0.13), (-1.8, -0.42, 0), 0.02)
        for y in (-1.08, 0.24):
            f.rivets("iron", [(-2.86, y, 0.155), (-2.62, y, 0.155)], 0.045)
        f.block("iron", (0.2, 0.17, 0.2), (0, -1.08, 0), 0.03)
        f.block("iron", (0.17, 0.17, 0.2), (-HITCH, -1.08, 0.02), 0.03)
    low = at(board, -HITCH, -1.08, 0)
    d = unit(v(pin[0], 0, pin[2]) - v(low[0], 0, low[2]))
    a = math.atan2(d[2], d[0]) * (1 - free) + math.radians(3) * free
    high = low + v(math.cos(a), 0, math.sin(a)) * PITMAN
    turned(f, "steel", low, high, [(0.045, 0), (0.05, 0.1), (0.066, 0.5), (0.05, 0.9), (0.045, 1)], 12)
    for q, r in ((low, 0.09), (high, 0.115)):
        joint(f, q, r, 0.9, "brass", "steel")
    # The foot on its board, or on its own
    on, sx, sy, sz, toe = p["step"]
    ankle = at(board, -2.68, -0.42, 0.5) * (1 - on) + v(sx, sy, sz + 0.34) * on
    ankle = turned_leg(f, at(hips, -0.36, -0.5, -0.1), ankle)
    clog(f, ankle, deg * (1 - on) + toe * on)


def top_beam(f, p, hips):
    """The top of the trestle, and the hanger with the bearing of the wheel."""
    with f.frame(hips):
        f.block("mahogany", (1.42, 1.3, 0.28), (0.04, 0.03, -0.02), 0.04)
        for x in (-0.42, 0.5):
            f.block("iron", (0.13, 1.34, 0.31), (x, 0.03, -0.02), 0.02)
            f.rivets("steel", [(x, -0.65, 0.05), (x, -0.65, -0.09)], 0.04, (0, -1, 0))
        x, y, z = WHEEL
        fold = min(1.0, max(0.0, -p["hips"][1] / 1.2))
        with f.frame(about((x + 0.1, 0, -0.12), "y", -84 * fold)):  # or it would go through the floor when he falls
            for e in (-0.42, 0.36):
                f.tube("enamel", curve([(x + 0.32 + e, -0.42, -0.12), (x + 0.1 + e * 0.75, -0.43, z * 0.55), (x, -0.43, z)], 14), [0.1, 0.07, 0.09],
                       12, flat=0.7)
            with f.frame(move(x, y + 0.3, z), UPRIGHT):
                f.lathe("brass", [(0.05, -0.12), (0.2, -0.12), (0.2, 0.08), (0.05, 0.08)], 22)


# ---------------------------------------------------------------------------------------------------------------------
# The bed
# ---------------------------------------------------------------------------------------------------------------------
SPINE = curve([(0.0, 0.05, 0.42), (0.42, 0.6, 0.5), (0.58, 1.2, 0.56), (0.36, 1.68, 0.5), (-0.22, 1.86, 0.37), (-0.88, 1.64, 0.22)], 28)


def back(f):
    """A lathe bed that has bent under its work: two cheeks of cast iron, on each a bright way, and a slot between them. The clamps are vertebrae."""
    c, h = SPINE[:, :2], SPINE[:, 2:3]
    d = np.gradient(c, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    n = np.stack([d[:, 1], -d[:, 0]], 1)
    outer, inner = c + n * h, c - n * h
    lay = lambda q, y=0.0: np.stack([q[:, 0], np.full(len(q), y), q[:, 1]], 1)
    with f.frame(UPRIGHT):
        f.plate("hole", np.vstack([c + n * h * 0.8, (c - n * h * 0.8)[::-1]]), 0.46)
        for s in (-1, 1):
            f.plate("enamel2", np.vstack([outer, inner[::-1]]), 0.09, s * 0.34)
    for s in (-1, 1):
        f.ribbon("enamel", lay(outer - n * 0.05, s * 0.3), 0.27, 0.12)
        f.ribbon("steel", lay(outer + n * 0.05, s * 0.3), 0.23, 0.11)
        f.ribbon("enamel", lay(inner + n * 0.04, s * 0.3), 0.27, 0.11)
        # Between the edges the casting is stiffened crosswise
        a, b = lay(outer - n * 0.08, s * 0.38), lay(inner + n * 0.06, s * 0.38)
        stops = (3, 6, 10, 13, 17, 20, 24)
        for k, (i, j) in enumerate(zip(stops, stops[1:])):
            f.beam("enamel", (a, b)[k % 2][i], (b, a)[k % 2][j], 0.09, 0.09, up=(0, 1, 0), bevel=0.02)
    for k, w in zip((3, 7, 11, 15, 19, 23), (0.15, 0.17, 0.18, 0.17, 0.15, 0.13)):
        q = lay(outer + n * 0.15)[k]
        with f.frame(aim(q, (n[k, 0], 0, n[k, 1]), up=(d[k, 0], 0, d[k, 1]))):
            f.block("brass", (w, 0.62, 0.13), (0, 0, 0), 0.03, taper=(0.75, 0.9))
            f.lathe("steel", [(0.02, 0.05), (0.085, 0.05), (0.085, 0.13), (0.05, 0.15), (0.02, 0.15)], 6, False)
    f.block("enamel", (1.02, 0.86, 0.13), (0.02, 0, 0.12), 0.03)
    f.rivets("brass", [(x, -0.38, 0.18) for x in (-0.38, 0.4)], 0.05)
    # The shaft that carries both arms, with a change gear on it
    x, y, z = SHOULDER
    f.rod("steel", (x, -y, z), (x, y, z), 0.12, segs=16)
    with f.frame(move(x, 0, z), UPRIGHT):
        for s in (-1, 1):
            f.lathe("enamel", [(0.05, s * 0.33 - 0.09), (0.34, s * 0.33 - 0.09), (0.34, s * 0.33 + 0.09), (0.05, s * 0.33 + 0.09)], 28)


# ---------------------------------------------------------------------------------------------------------------------
# Arms and fists
# ---------------------------------------------------------------------------------------------------------------------
def arm(f, a, b, longs, bow, thick=1.0):
    """Turned oak from the shoulder to the elbow and on to the wrist."""
    elbow, b = bent(a, b, *longs, bow)
    k = thick
    f.ball("oak", a, 0.26 * k, 20)
    turned(f, "oak", a, elbow, [(0.15 * k, 0), (0.2 * k, 0.2), (0.21 * k, 0.3), (0.13 * k, 0.72), (0.2 * k, 0.76), (0.2 * k, 0.82),
                                (0.13 * k, 0.85), (0.13 * k, 1)], 20)
    turned(f, "oak", elbow, b, [(0.12 * k, 0), (0.12 * k, 0.12), (0.18 * k, 0.16), (0.18 * k, 0.22), (0.13 * k, 0.26), (0.17 * k, 0.45),
                                (0.1 * k, 0.9), (0.1 * k, 1)], 20)
    joint(f, elbow, 0.18 * k)
    d = unit(b - elbow)
    turned(f, "brass", b - d * 0.2, b + d * 0.03, [(0.11 * k, 0), (0.15 * k, 0.15), (0.17 * k, 1)], 18)


def chuck(f, r=0.3):
    """Three jaws on a disc, along z from 0 on. In the frame that spins."""
    f.lathe("steel", [(0.05, 0), (r * 0.8, 0), (r, 0.04), (r, 0.15), (r * 0.9, 0.18), (0.05, 0.18)], 28)
    for k in range(3):
        with f.frame(turn("z", 120 * k + 30)):
            f.block("iron", (0.17, 0.12, 0.12), (r * 0.74, 0, 0.23), 0.02)
            f.block("iron", (0.1, 0.12, 0.22), (0.18, 0, 0.27), 0.02)


def headstock(f, p, fist):
    """The near fist: two bearings with the pulley between them, and the chuck. z runs along the spindle, x is up."""
    with f.frame(fist):
        for z in (-0.22, 0.2):
            f.block("enamel", (0.52, 0.46, 0.13), (-0.02, 0, z), 0.05)
            with f.frame(move(0, 0, z)):
                f.lathe("brass", [(0.08, -0.085), (0.15, -0.085), (0.15, 0.085), (0.08, 0.085)], 20)
        f.block("enamel", (0.15, 0.44, 0.58), (0.3, 0, -0.01), 0.045)
        with f.spinning("z", p["spindle"]):
            f.lathe("mahogany", [(0.05, -0.13), (0.27, -0.13), (0.27, -0.06), (0.21, 0.0), (0.27, 0.06), (0.27, 0.11), (0.05, 0.11)], 24, crease=30)
            f.rod("steel", (0, 0, -0.44), (0, 0, 0.3), 0.075, segs=12)
            f.lathe("brass", [(0.03, -0.46), (0.13, -0.46), (0.13, -0.35), (0.03, -0.35)], 6, False)
            with f.frame(move(0, 0, 0.29)):
                chuck(f)


def tailstock(f, p, fist, work):
    """The far fist: a barrel that a handwheel drives forward, and a chuck that holds on to the work."""
    with f.frame(fist):
        f.block("enamel", (0.5, 0.46, 0.4), (0, 0, 0.02), 0.07)
        f.lathe("enamel2", [(0.05, -0.34), (0.17, -0.34), (0.2, -0.17), (0.05, -0.17)], 20)
        f.block("brass", (0.1, 0.1, 0.26), (0.31, -0.12, 0.02), 0.03)
        with f.spinning("z", p["tail"]):
            f.rod("steel", (0, 0, -0.54), (0, 0, 0.3), 0.07, segs=12)
            with f.frame(move(0, 0, -0.47)):
                f.ring("brass", 0.31, 0.05, segs=32, thin=10)
                for k in range(4):
                    a = math.radians(90 * k + 35)
                    f.rod("brass", (0.05 * math.cos(a), 0.05 * math.sin(a), 0), (0.3 * math.cos(a), 0.3 * math.sin(a), 0), 0.038, segs=8)
                f.lathe("brass", [(0.02, -0.07), (0.1, -0.07), (0.1, 0.06), (0.02, 0.06)], 16)
                f.rod("mahogany", (0.31, 0, -0.02), (0.31, 0, -0.24), 0.05, 0.065, segs=12)
        with f.spinning("z", p["spun"]):
            with f.frame(move(0, 0, 0.26)):
                chuck(f, 0.26)
            with f.frame(move(0, 0, JAW)):
                work(f, p)


# ---------------------------------------------------------------------------------------------------------------------
# Head
# ---------------------------------------------------------------------------------------------------------------------
def cap(f):
    """The cone pulley of a lathe: three steps, and round the lowest the cord he keeps for a hatband."""
    f.lathe("steel", [(0.05, 0), (0.62, 0), (0.63, 0.23), (0.47, 0.25), (0.48, 0.47), (0.32, 0.49), (0.33, 0.7), (0.04, 0.72)], 36, crease=30)
    for r, z in ((0.63, 0.0), (0.625, 0.2), (0.485, 0.44), (0.335, 0.67)):
        f.lathe("steel", [(r - 0.04, z), (r + 0.03, z), (r + 0.03, z + 0.045), (r - 0.04, z + 0.045)], 36)
    for z in (0.09, 0.155):
        with f.frame(move(0, 0, z)):
            f.ring("lake", 0.632, 0.036, segs=40, thin=8)
    f.lathe("brass", [(0.02, 0.7), (0.1, 0.7), (0.1, 0.8), (0.05, 0.85), (0.02, 0.85)], 14)


def face(f, p):
    """A turned block with the dead centre for a nose. It looks along -x."""
    f.lathe("mahogany", [(0.05, -0.52), (0.28, -0.52), (0.4, -0.42), (0.49, -0.16), (0.5, 0.1), (0.46, 0.34), (0.4, 0.5), (0.05, 0.5)], 32, crease=60)
    with f.frame(aim((-0.42, 0, -0.03), (-1, 0, -0.22), up=(0, 0, 1))):
        f.lathe("brass", [(0.05, 0), (0.2, 0), (0.2, 0.08), (0.16, 0.12), (0.05, 0.12)], 20)
        f.lathe("steel", [(0.13, 0.08), (0.145, 0.2), (0.155, 0.32), (0.02, 0.74)], 20)
    for s in (-1, 1):
        with f.frame(aim((-0.46, s * 0.25, 0.17), (-1, s * 0.42, 0.02), up=(0, 0, 1))):  # x up, z out to the hero
            f.lathe("glow", [(0.18, -0.06), (0.175, 0.0), (0.1, 0.03), (0.02, 0.035)], 26, crease=80)
            f.lathe("hole", [(0.075, 0.037), (0.02, 0.045)], 16, crease=80)
            # Lids of the same wood as the face
            h = 1 - 2 * min(max(p["lids"], 0.02), 0.98)
            a = math.degrees(math.asin(h))
            with f.frame(turn("z", -90)):
                f.plate("mahogany", disc(0.185, 17, a, 180 - a), 0.03, 0.06)
    up, tip = p["specs"]
    with f.frame(move(-0.53 - 0.7 * up, 0, 0.17 + up), turn("y", tip)):
        for s in (-1, 1):
            with f.frame(aim((0, s * 0.25, 0), (-1, s * 0.42, 0.02), up=(0, 0, 1))):
                f.ring("gilt", 0.205, 0.046, segs=30, thin=10)
            f.rod("gilt", (0.07, s * 0.44, 0.02), (0.59, s * 0.53, 0.04), 0.028, segs=8)
        f.tube("gilt", curve([(0.0, -0.08, 0.02), (-0.03, 0, 0.08), (0.0, 0.08, 0.02)], 8), 0.032, 8)
    # Brows and moustache are shavings too
    for s in (-1, 1):
        with f.frame(move(-0.56, s * 0.07, 0.36), turn("x", s * p["brow"])):
            lock(f, [(-0.02, 0, 0), (-0.05, s * 0.16, 0.08), (0.02, s * 0.32, 0.07), (0.09, s * 0.42, -0.02)], (-0.5, 0, 1), 0.13, 0.05, 1.0,
                 (0, 0, 1), 0.0)
        ringlet(f, [(-0.6, s * 0.03, -0.17), (-0.63, s * 0.2, -0.27), (-0.55, s * 0.43, -0.3), (-0.42, s * 0.62, -0.17)], (0.1, 0.06), 3.2, 0.17,
                0.6, hand=s)


def gouge(f):
    """Behind the ear, handle up; its middle is the origin and it lies along x."""
    turned(f, "boxwood", v(0.02, 0, 0), v(0.62, 0, 0), [(0.05, 0), (0.075, 0.08), (0.06, 0.2), (0.095, 0.62), (0.06, 0.96), (0.03, 1)], 14)
    turned(f, "brass", v(-0.06, 0, 0), v(0.06, 0, 0), [(0.06, 0), (0.065, 1)], 12)
    f.beam("steel", (-0.62, 0, 0), (-0.04, 0, 0), 0.05, 0.13, up=(0, 0, 1), bevel=0.012)


def beard(f, p, head):
    down = p["beard"]
    chin = at(head, -0.2, 0, -0.34)
    axis = hanging(chin, v(0, 0, 0), 0.9, down, v(-1, 0, 0), 0.2)
    f.tube("curl", curve(axis, 14), [0.3, 0.36, 0.3, 0.2, 0.06], 16)
    for k, (deg, long, r, z, thick) in enumerate(LOCKS):
        a = math.radians(deg)
        root = at(head, -r * math.cos(a), r * math.sin(a), z)
        out = head[:3, :3] @ v(-math.cos(a), math.sin(a), 0)
        late = 1 + 0.12 * ((k * 5) % 3 - 1)
        axis = hanging(root, out, long, (down[0], down[1] * late, down[2]), unit(v(out[0] - 0.5, out[1] * 1.3 - 0.2, 0)))
        ringlet(f, axis, (thick, thick * 0.6), round(long / 0.3 + 0.4, 1), 0.22, k * 2.3, hand=(-1) ** k)


# ---------------------------------------------------------------------------------------------------------------------
# All of him
# ---------------------------------------------------------------------------------------------------------------------
def turner(belly, work, above, crown=cap, **pose):
    p = {**REST, **pose}
    f = Foe()
    x, z, tilt = p["hips"]
    hips = move(HIPS[0] + x, 0, HIPS[1] + z) @ turn("y", -tilt)
    axle = hips @ move(*WHEEL) @ UPRIGHT
    a = math.radians(p["wheel"])
    pin = at(axle, CRANK * math.cos(a), CRANK * math.sin(a), 0.3)
    left, down, lies = p["loose"]
    # On its own the wheel stands on the floor, and lies down away from the viewer
    w = math.radians(lies)
    alone = v(HIPS[0] + WHEEL[0] - left, WHEEL[1] + RIM * math.sin(w), RIM * math.cos(w) + 0.13 * math.sin(w))
    axle[:3, 3] += (alone - axle[:3, 3]) * down
    axle = axle @ turn("x", -lies)
    underframe(f, p, hips, pin)
    top_beam(f, p, hips)
    bed = hips @ move(0.03, 0, 0.1) @ turn("z", p["twist"]) @ turn("y", -p["lean"])
    with f.frame(bed):
        back(f)
    above(f, p, bed, hips)
    # The headstock points along the work, and the tailstock back at it
    line = way(*p["line"])
    near = v(*p["near"])
    fist = aim(near, line)
    far = near + line * SPAN + v(*p["far"])
    cuff = p["club"][2]
    grip = grasp(p["club"][0] - p["line"][0], p["club"][1] + p["line"][1] + 180)
    grip[:3, 3] = far
    sx, sy, sz = SHOULDER
    arm(f, at(bed, sx, sy + 0.04, sz), at(grip @ turn("z", cuff), 0.24, 0, 0), p["reach"], v(*p["elbow"]))
    tailstock(f, p, grip, work)
    # Neck and head
    neck = at(bed, -0.86, 0, 1.64)
    hx, hz = p["head"]
    middle = neck + v(-0.5 + hx, 0, -0.3 + hz)
    turned(f, "steel", neck + unit(neck - middle) * 0.1, middle, [(0.17, 0), (0.15, 0.3), (0.15, 1)], 18)
    turned(f, "brass", neck + unit(neck - middle) * 0.12, neck + unit(middle - neck) * 0.06, [(0.2, 0), (0.23, 0.3), (0.23, 0.7), (0.19, 1)], 20)
    head = move(*middle) @ turn("z", p["twist"] + p["look"]) @ turn("y", -p["nod"]) @ turn("x", p["tilt"]) @ scale(1.08)
    # Neither throws shade: the beard and the back would lie in the dark
    with f.frame(head), f.turning("z", 0):
        face(f, p)
        hop, slip = p["hat"]
        with f.frame(move(-0.5, 0, 0.47 + hop), turn("y", -slip - 2), move(0.52, 0, 0)):
            crown(f)
    beard(f, p, head)
    gx, gy, gz, spun = p["gouge"]
    with f.frame(move(gx, gy, gz), head, move(0.2, -0.56, 0.2), turn("y", -34 + spun)):
        gouge(f)
    arm(f, at(bed, sx, -sy - 0.04, sz), at(fist, 0.16, 0, -0.36), UPPER, v(1.0, -0.3, -0.6))
    headstock(f, p, fist)
    belly(f, p, axle, fist)
    # Shavings on the floor, and one on its way there
    for q, s in (((-2.05, -0.62, 0.13), 1.3), ((-1.8, -0.98, 0.09), 0.85), ((-0.62, -1.3, 0.1), 1.0)):
        with f.frame(move(*q), turn("z", 60 * s + 200 * q[0]), scale(s)):
            ringlet(f, [(-0.14, 0, 0), (0, 0.02, 0.03), (0.15, 0, 0)], (0.1, 0.07), 2.5, 0.12)
    fly(f, p["chip"])
    splinters(f, *p["burst"])
    return f


def splinters(f, t, *start):
    """What flies off where the club lands. Out of use they are hidden inside him, for the picture is made as wide as all there is at rest."""
    used = 0 < t < 1
    for k in range(7):
        a, far = math.radians(20 + 47 * k), (0.8 + 0.25 * (k % 3)) * max(t, 0.0) ** 0.6  # fast at first
        q = v(*start) + v(-math.cos(a) * far, -0.3, (0.3 + 0.7 * abs(math.sin(a))) * far - 1.5 * t * t) if used else v(0, 0, 1)
        with f.frame(move(*q), turn("y", 70 * k + 400 * t if used else 0), scale(max(1e-4, min(1.0, 5 * t, 2.6 * (1 - t))) if used else 1e-4)):
            ringlet(f, [(-0.13, 0, 0), (0, 0.02, 0.03), (0.14, 0, 0)], (0.085, 0.05), 1.6, 0.12)


def fly(f, t):
    """A shaving: it curls off the work until 0.35, falls until 0.9, and is one of those on the floor."""
    grown = min(1.0, max(t, 0.0) / 0.3) * min(1.0, max(0.0, (1 - t) / 0.08))
    drop = min(1.0, max(0.0, (t - 0.35) / 0.55))
    x = -1.62 - 0.28 * drop + 0.13 * math.sin(drop * 9) * (1 - drop)
    with f.frame(move(x, -0.38 - 0.35 * drop, 2.62 + (0.12 - 2.62) * drop ** 1.5), turn("y", 90 * (1 - drop) + 140 * drop), turn("x", 200 * drop),
                 scale(max(grown, 1e-4))):
        ringlet(f, [(-0.14, 0, 0), (0, 0.02, 0.03), (0.15, 0, 0)], (0.13, 0.09), 2.5, 0.15)


# ---------------------------------------------------------------------------------------------------------------------
# How he moves
# ---------------------------------------------------------------------------------------------------------------------
START_WHEEL = 40.0


def idle(i):
    """The wheel goes round twice, and the treadle with it; the work goes round three times and one shaving comes off."""
    w = i / 24 * TAU
    s, late = math.sin(w), math.sin(w - 0.9)
    return dict(
        wheel=START_WHEEL + i * 30, spindle=i * 45.0, spun=-i * 45.0, chip=i / 24,
        lean=0.5 * s, nod=REST["nod"] + 1.0 * late, beard=(4 + 1.0 * late, 3 * math.sin(w - 1.6), 0.0),
        lids={14: 0.65, 15: 0.97, 16: 0.65}.get(i, REST["lids"]),
    )


START = {**REST, **idle(0)}


# The wheel is seen from its side if the work points at the viewer a little. The far arm goes under the beard then, or it would hide the face
WHEELED = {**START, "near": (0.55, -1.3, 2.95), "line": (-5.0, -4.0), "elbow": (-0.5, 0.7, -1.0), "reach": (1.98, 1.84)}


def act(i, poses, start=START, **fixed):
    """Frame `i` on the way through `poses`, each a frame number and what differs then from the start."""
    return {**start, **play(i, start, poses, **fixed)}


def home_of(start):
    """Where the far fist has the work between both."""
    return v(*start["near"]) + way(*start["line"]) * SPAN


def held(where, up, off=180.0, cuff=0.0, near=START["near"], line=START["line"]):
    """The far fist at `where`, and the club `up` degrees: 0 is backward, 90 over his head, 180 at the hero and 270 at the floor."""
    return dict(near=near, line=line, far=tuple(v(*where) - v(*near) - way(*line) * SPAN), club=(up + line[0], off - 180 - line[1], cuff))


def hit(i, start=START):
    """The spectacles jump, the gouge flies up from behind his ear, turns over twice and is back in its place."""
    (x, y, z), (up, off) = start["near"], start["line"]
    back = dict(hips=(0.08, 0.02, -4.0), lean=-11.0, near=(x + 0.04, y, z + 0.14), line=(up - 7.0, off - 3.0), head=(0.16, 0.1), nod=-14.0, tilt=9.0,
                look=2.0, hat=(0.3, -12.0), specs=(0.24, -16.0), lids=0.02, brow=16.0,
                gouge=(0.2, -0.2, 0.62, 230.0), beard=(34.0, 60.0, 0.0), step=(1.0, -1.72, -0.42, 0.62, 24.0))
    over = dict(hips=(0.1, 0.0, -3.0), lean=-7.0, near=(x + 0.08, y, z + 0.02), line=(up + 2.0, off + 1.0), head=(0.1, 0.02), nod=2.0, tilt=-8.0,
                look=16.0,
                hat=(0.16, 4.0), specs=(0.36, 14.0), lids=0.05, brow=8.0,
                gouge=(0.24, -0.26, 0.86, 470.0), beard=(-6.0, 20.0, 6.0), step=(1.0, -1.66, -0.42, 0.46, 10.0))
    fore = dict(hips=(-0.03, 0.0, 1.0), lean=4.0, near=(x - 0.03, y, z - 0.03), line=(up - 1.0, off), head=(-0.04, -0.03), nod=14.0, tilt=2.0,
                hat=(0.0, 3.0), specs=(0.02, -4.0), lids=0.5, brow=-10.0,
                gouge=(0.05, -0.05, 0.16, 690.0), beard=(-6.0, -20.0, 0.0), step=(0.35, -1.5, -0.42, 0.1, 0.0))
    return act(i, [(0, {}), (1, back), (3, over), (5, fore), (7, dict(gouge=(0.0, 0.0, 0.0, 720.0)))], start,
               wheel=START["wheel"] + (0, -14, 4, 70, 160, 240, 305, 360)[i],
               spindle=(0, -20, 10, 100, 200, 280, 330, 360)[i], spun=-(0, -20, 10, 100, 200, 280, 330, 360)[i], tail=(0, 60, 130, 200, 260, 310,
                   345, 360)[i])


def strike(i, start=START):
    """He takes the work off the lathe, brings it round over his head and down on the hero, and with a twirl it is back between the centres."""
    x, y, z = start["near"]
    line = start["line"]
    # Where the fist is at home is not the same for all work
    home = lambda *q: v(*q) + (home_of(start) - home_of(START))
    here = functools.partial(held, near=start["near"], line=line)
    off = dict(here(home(-2.72, -0.16, 2.58), -line[0], 180 + line[1]), lean=-3.0, nod=2.0, look=6.0, lids=0.45, brow=-14.0, beard=(8.0, 8.0, 0.0))
    lift = dict(here((-1.3, 0.8, 4.35), 12, 178, 20), hips=(0.08, -0.04, -2.0), lean=-4.0, nod=2.0, look=4.0, lids=0.4, brow=-20.0,
                beard=(16.0, 16.0, 0.0), elbow=(-0.4, 0.5, 1.0), step=(1.0, -1.7, -0.42, 0.5, 14.0))
    high = dict(here((0.0, 0.95, 4.72), 14, 176, 40, near=(x + 0.1, y, z)), hips=(0.14, -0.12, -3.0), lean=-5.0, head=(0.06, -0.1), nod=4.0,
                look=2.0, lids=0.35, brow=-24.0, beard=(22.0, 20.0, 0.0),
                elbow=(-0.5, 0.6, 1.0), step=(1.0, -1.9, -0.42, 0.7, 26.0))
    swing = dict(here((-1.7, 0.5, 4.0), 122, 176, 110, near=(x - 0.1, y, z)), hips=(-0.16, -0.06, 2.0), lean=6.0, nod=2.0, look=4.0, lids=0.2,
                 brow=-26.0, hat=(0.1, -10.0), beard=(-16.0, -26.0, 0.0),
                 elbow=(0.0, 0.6, 1.0), step=(1.0, -2.2, -0.42, 0.3, 10.0))
    blow = dict(here((-2.7, 0.12, 2.76), 206, 178, 180, near=(x - 0.22, y, z - 0.1)), hips=(-0.3, -0.06, 4.0), lean=14.0, head=(0.12, 0.06),
                nod=-6.0, look=8.0, lids=0.12, brow=-28.0, hat=(0.14, -8.0), beard=(-26.0, -44.0, 0.0),
                elbow=(0.2, 0.7, 1.0), step=(1.0, -2.3, -0.42, 0.0, 0.0), feet=((0.0, 0.08), (0.0, 0.0), (0.0, 0.08)))
    through = {**blow, **here((-3.0, 0.06, 2.2), 226, 178, 190, near=blow["near"]), "hips": (-0.34, -0.08, 5.0), "lean": 20.0, "nod": 2.0,
               "hat": (0.0, 8.0), "beard": (10.0, 26.0, 0.0), "specs": (0.06, 0.0)}
    stay = {**through, **here((-2.94, 0.06, 2.34), 221, 178, 190, near=blow["near"]), "lean": 18.0, "nod": 0.0, "hat": (0.0, 2.0),
            "beard": (6.0, 24.0, 0.0), "specs": (0.0, 0.0), "feet": ((0.0, 0.0), (0.0, 0.0), (0.0, 0.0))}
    twirl = dict(here((-2.6, -0.5, 2.9), 300, 196, 280, near=(x - 0.1, y, z - 0.03)), hips=(-0.14, -0.04, 2.0), lean=10.0, look=8.0, lids=0.3,
                 brow=-10.0, beard=(-8.0, -20.0, 0.0), elbow=(-0.3, 0.6, 1.0), step=(1.0, -1.9, -0.42, 0.36, 8.0))
    back = dict(here(home(-2.6, -0.2, 2.6), 360 - line[0], 180 + line[1], 360), hips=(-0.02, 0.0, 0.0), lean=1.0, lids=0.4, brow=-4.0,
                beard=(6.0, 10.0, 0.0),
                step=(0.25, -1.6, -0.42, 0.3, 4.0))
    rest = dict(club=(360.0, 0.0, 360.0))
    return act(i, [(0, {}), (2, off), (3, lift), (5, high), (6, swing), (7, blow), (8, through), (9, stay), (11, twirl), (12, back), (13, rest)],
               start,
               wheel=START["wheel"] + i * 360 / 13, spindle=i * 720 / 13,
               spun=-(0, 50, 100, 135, 150, 150, 150, 150, 150, 150, 160, 195, 270, 360)[i],
               burst=(max(0.0, min(1.0, (i - 6) / 5)), -4.25, -0.1, 1.55), tail=(0, 120, 200, 220, 220, 220, 220, 230, 220, 220, 220, 200, 100, 0)[i])


def fall(i, start=START):
    """The wheel drops from its bearings and rolls out from under him. He folds up like the trestle he is, and the beard comes down last."""
    x, y, z = start["near"]
    stiff = dict(hips=(0.05, 0.04, -3.0), lean=-7.0, nod=-8.0, look=16.0, lids=0.02, brow=16.0, specs=(0.08, 0.0), hat=(0.1, -5.0),
                 beard=(14.0, 14.0, 0.0), step=(0.0, -1.7, -0.42, 0.4, 0.0))
    sway = dict(held((-2.2, 0.2, 2.8), 14, 196, near=(x + 0.04, y, z - 0.08), line=start["line"]), hips=(0.06, -0.16, -4.0), lean=-10.0, nod=10.0,
                look=20.0, tilt=5.0,
                lids=0.05, brow=18.0, beard=(20.0, 24.0, 0.0), step=(1.0, -1.7, -0.42, 0.25, 12.0), cord=0.7)
    drop = dict(held((-1.8, 0.7, 2.7), 60, 180, 60, (0.35, -1.2, 1.9), (10.0, 20.0)), hips=(0.16, -1.1, -2.0), lean=2.0, nod=-6.0, look=18.0,
                tilt=-4.0, lids=0.02, brow=18.0, specs=(0.16, -8.0), hat=(0.28, -6.0), beard=(60.0, 70.0, 0.0),
                step=(1.0, -1.6, -0.42, 0.1, 20.0), feet=((-0.15, 0.0), (0.0, 0.0), (-0.15, 0.0)), cord=1.0)
    land = dict(held((-1.1, 0.95, 1.4), 165, 180, 150, (0.25, -1.14, 0.62), (0.0, 14.0)), hips=(0.3, -1.72, 0.0), lean=14.0, nod=18.0, look=20.0,
                tilt=4.0, lids=0.4, brow=10.0, hat=(0.34, -8.0), specs=(0.24, -10.0), beard=(80.0, 80.0, 0.0),
                step=(1.0, -1.66, -0.42, 0.0, 36.0), feet=((-0.3, 0.0), (0.1, 0.0), (-0.3, 0.0)), cord=1.0)
    bounce = {**land, **held((-0.95, 0.95, 0.9), 184, 180, 170, land["near"], land["line"]), "hips": (0.3, -1.58, 0.0), "lean": 26.0,
              "hat": (0.1, 6.0), "specs": (0.0, 8.0), "beard": (50.0, 90.0, 0.0), "lids": 0.6}
    fold = {**land, **held((-0.9, 0.95, 0.72), 181, 180, 180, land["near"], land["line"]), "hips": (0.28, -1.72, 0.0), "lean": 38.0, "nod": 22.0,
            "tilt": 8.0, "hat": (0.0, 12.0), "specs": (-0.06, 12.0), "beard": (36.0, 84.0, 0.0), "lids": 0.85, "brow": 4.0}
    end = {**fold, "lean": 36.0, "nod": 25.0, "hat": (0.0, 17.0), "beard": (6.0, 10.0, 0.0), "lids": 0.98}
    late = {**end, "beard": (20.0, 54.0, 0.0)}
    gone = float(np.interp(i, [0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 15], [0, 0, 0.18, 0.7, 1.3, 1.86, 2.34, 2.66, 2.82, 2.88, 2.9]))
    dropped = float(np.interp(i, [2, 3, 4], [0, 0.6, 1]))
    lies = float(np.interp(i, [0, 7, 8, 9, 10, 11, 12, 13, 14, 15], [0, 0, 5, 18, 46, 40, 47, 44, 45.5, 45]))
    return act(i, [(0, {}), (2, stiff), (4, sway), (6, drop), (7, land), (8, bounce), (10, fold), (12, late), (14, end), (15, end)], start,
               loose=(gone, dropped, lies), wheel=START["wheel"] + 24 * min(i, 3) + math.degrees(gone / RIM),
               spindle=float(np.interp(i, [0, 1, 2, 3, 4, 5, 6, 8, 10], [0, 45, 88, 126, 158, 184, 204, 226, 232])),
               spun=-float(np.interp(i, [0, 1, 2, 3, 4], [0, 40, 64, 72, 74])), chip=float(np.interp(i, [0, 4, 15], [0, 0.35, 0.9])))


def nudged(clip, moves):
    """A clip of the Wheelwright. His work is so wide that the fist has to pass farther from him: `moves` are (frame, x, y, z), and how far the
    near fist gives way to the back."""
    def pose(i):
        p = {**WHEELED, **clip(i)}
        by = [float(np.interp(i, [m[0] for m in moves], [m[k] for m in moves])) for k in (1, 2, 3, 4)]
        # So long an arm would put its elbow through the top of the sheet
        a, b, c = p["elbow"]
        return {**p, "elbow": (a - 0.7 * max(c, 0), b, min(c, 0.25)), "far": tuple(v(*p["far"]) + v(*by[:3])),
                "near": tuple(v(*p["near"]) + v(by[3], 0, 0)),
                "burst": (p["burst"][0], p["burst"][1] + 0.42, *p["burst"][2:])}
    return pose


STILL = (0, 0, 0, 0, 0)
wheel_clips = dict(
    idle=nudged(idle, [STILL]),
    hit=nudged(functools.partial(hit, start=WHEELED), [STILL, (1, 0, 0, 0, 0.25), (3, 0, 0, 0, 0.15), (5, 0, 0, 0, 0)]),
    strike=nudged(functools.partial(strike, start=WHEELED), [(2, 0, 0, 0, 0), (3, -0.45, 0.75, -0.38, 0), (4, 0, 0.75, -0.4, 0),
                                                            (5, 0, 0.75, -0.33, 0), (7, 0.55, 0, 0, 0), (9, 0.52, 0, 0, 0),
                                                             (10, 0.5, 0, 0, 0), (11, 0.1, -0.2, 0.1, 0), (12, 0, 0, 0, 0)]),
    fall=nudged(functools.partial(fall, start=WHEELED), [STILL, (2, 0, 0, 0, 0.12), (4, 0, 0.3, 0, 0), (5, -0.1, 0.7, 0, 0), (6, 0, 0.4, 0.2, 0),
                                                         (8, 0, 0.1, 0.12, 0), (15, 0, 0.1, 0.12, 0)]))


STUFFS = dict(
    enamel=stuff((146, 214, 156), (14, 50, 34), 1.0, 0.5),
    enamel2=stuff((122, 196, 146), (10, 44, 32), 1.0, 0.45),
    ash=stuff((255, 232, 178), (104, 68, 24), 0.95, 0.36),
    shaving=stuff((255, 240, 204), (104, 68, 32), 0.85, 0.2, 0.75),
    curl=stuff((236, 200, 150), (96, 58, 28), 1.0, 0.5, 0.75),
    bark=stuff((150, 92, 62), (48, 22, 14), 1.0, 0.6),
    gut=stuff((226, 62, 56), (84, 10, 16), 1.0, 0.1, 0.8),
)
# He cuts gunmetal, and that is what his beard is made of
CUTTER = STUFFS | dict(
    enamel=stuff((104, 154, 232), (12, 24, 72), 1.0, 0.5),
    enamel2=stuff((78, 124, 210), (10, 20, 66), 1.0, 0.45),
    shaving=stuff((255, 164, 88), (118, 42, 10), 1.0, 0.2, 0.75),
    curl=stuff((214, 112, 56), (96, 32, 12), 1.0, 0.5, 0.75),
    glow=stuff((255, 252, 232), (120, 84, 40), 0.7, 0.0, 0.7, True),
    plate=stuff((255, 206, 96), (106, 58, 8), 1.0, 0.2),
)

# He turns steel tyres, and his beard is what comes off them
RAILWAY = STUFFS | dict(
    enamel=stuff((250, 196, 82), (98, 54, 8), 1.0, 0.45),
    enamel2=stuff((226, 164, 58), (88, 46, 8), 1.0, 0.42),
    oak=stuff((176, 108, 72), (58, 24, 14), 1.0, 0.5),
    shaving=stuff((206, 222, 240), (38, 50, 84), 0.9, 0.2, 0.75),
    curl=stuff((128, 150, 188), (28, 38, 68), 1.0, 0.5, 0.75),
    glow=CUTTER["glow"],
    red=stuff((236, 56, 44), (86, 8, 12), 1.0, 0.3),
    tyre=stuff((206, 218, 234), (34, 42, 66), 1.0, 0.34),
)

FOES = {
    "turner": dict(make=functools.partial(turner, flywheel, baluster, nothing), clips=dict(idle=idle, hit=hit, strike=strike, fall=fall),
                   room=(150, 46, 10), stuffs=STUFFS, **VIEW),
    "turner_plate": dict(make=functools.partial(turner, dividing_plate, cut_wheels, nothing, wheel_cap),
                         clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(150, 46, 10), stuffs=CUTTER, **VIEW),
    "turner_wheel": dict(make=functools.partial(turner, flywheel, driving_wheel, nothing, chimney), clips=wheel_clips, room=(150, 60, 10),
                         stuffs=RAILWAY, **VIEW),
}
