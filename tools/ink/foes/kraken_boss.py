"""The Atlantic Cable: the kraken without a board, nothing but cable. Two thousand miles of it have come up from the bed of the sea with barnacles on.

It is one cable. It lies in coils, rises out of them as thick as a tree, and its cut end is the head: armour wires that stand off like a mane, hemp,
gutta-percha, and in the middle the seven copper wires, which are the eye. Signals run up the trunk to it, short and long. The eight arms are those of
the kraken. When it falls the signal fails, the trunk comes down over its own coils, and the sea runs out from under it.

`kraken_boss(**pose)`; what only it has stands in `MORE`.
"""

from __future__ import annotations

import math

import numpy as np

import kraken as small
from kit import TAU, Foe, aim, curve, frames, move, scale, stuff, turn, unit, v
from kraken import LID, NONE, REST, braid, core, sparks, ways
from still import play

VIEW = dict(yaw=0, raised=8)
DAY = move(0, 0, 60)

# The trunk from the top of the coils to the cut
STANDS = ((0.62, 0.42, 1.62), (0.98, 0.5, 2.2), (0.98, 0.36, 2.95), (0.52, 0.1, 3.5), (-0.02, -0.28, 3.5), (-0.4, -0.78, 3.28))
MORE = dict(
    trunk=STANDS,
    gaze=(-0.42, -0.1), lid=(0.34, 14.0), low=0.08, iris=1.0, blind=0.0,
    # where the eye looks, how far it is shut and slants, and whether it has gone out
    mane=0.0,  # -1 the wires lie back, 1 they stand out
    sag=0.0, swell=0.0,  # the coils
    signal=0.0,  # how far the signal has come, 0 to 1
    arc=0.0,  # the discharge from the eye to the hero
    pool=0.0, weed=0.0,
)
BED, RISE, STRANDS = 150, 90, 8  # points along the coils and along the trunk, and wires of the armour


def cable(p):
    """The way of the great cable, how thick it is, and a frame at every point."""
    t = np.linspace(0, 1, BED)
    s = p["sag"]
    a = 2.55 + t * 3.35 * TAU
    r = np.interp(t, (0, 0.3, 0.62, 0.86, 1.0), (1.36, 1.34, 1.16, 0.88, 0.75)) * (1 + 0.02 * p["swell"]) * (1 + 0.1 * s)
    z = (0.3 + 1.38 * t ** 1.08) * (1 - 0.3 * s) + 0.3 * 0.3 * s
    bed = np.stack([r * np.cos(a), 0.86 * r * np.sin(a), z], 1)
    rise = np.array(p["trunk"], float)
    # The trunk goes on from where the coils end, whichever way they lie
    rise[0] = rise[0] * 0.4 + (bed[-1] + (bed[-1] - bed[-6]) * 1.2) * 0.6
    up = curve(np.vstack([bed[-9], bed[-1], rise]), 400)
    k = int(np.argmin(np.linalg.norm(up - bed[-1], axis=1)))
    up = curve(up[k:], RISE + 1)[1:]
    way = np.vstack([bed, up])
    thick = np.concatenate([np.full(BED, 0.29), np.interp(np.linspace(0, 1, RISE), (0, 0.4, 0.8, 1), (0.3, 0.37, 0.43, 0.5))])
    return way, thick, np.array(frames(way, (0, 0, 1)))


def armour(f, way, thick, fr):
    """Iron wires laid round the core, two and two alike."""
    n, m = len(way), 7
    f.tube("seam", way, thick * 0.97, 16, up=(0, 0, 1))
    twist = np.cumsum(np.concatenate([[0], np.linalg.norm(np.diff(way, axis=0), axis=1)]))
    twist = np.linspace(0, 1, n) * TAU * 7.5  # by the point and not by the length, so that nothing creeps when it bends
    w = math.pi / STRANDS * 0.95
    d = np.linspace(-w, w, m)
    out = 1 + 0.13 * np.cos(d / w * math.pi / 2)
    tri = [q for i in range(n - 1) for j in range(m - 1) for a in (i * m + j,) for q in ((a, a + 1, a + m), (a + 1, a + m + 1, a + m))]
    far = np.linspace(0, 1, n) * 16
    for k in range(STRANDS):
        b = k / STRANDS * TAU + twist[:, None] + d[None]
        pts = way[:, None] + thick[:, None, None] * out[None, :, None] * (np.cos(b)[..., None] * fr[:, None, :3, 0] + np.sin(b)[..., None] * fr[:,
                None, :3, 1])
        f.add(("iron", "iron2", "iron", "iron3")[k % 4], pts.reshape(-1, 3), tri, True, None, (np.repeat(far, m), np.tile(d * 0.3, n), 0.2))


def on_it(way, thick, fr, i, deg):
    """A frame on the skin of the cable at point `i`, `deg` around it, z out of it."""
    a = math.radians(deg)
    out = fr[i, :3, 0] * math.cos(a) + fr[i, :3, 1] * math.sin(a)
    return aim(way[i] + out * thick[i] * 1.08, out, fr[i, :3, 2])


def toward(i, tilt):
    """The side of the cable that looks at the viewer and `tilt` up, at point `i` while it is at rest."""
    want = v(0.0, -math.cos(math.radians(tilt)), math.sin(math.radians(tilt)))
    fr = AT_REST[i]
    return math.degrees(math.atan2(want.dot(fr[:3, 1]), want.dot(fr[:3, 0])))


AT_REST = cable({**REST, **MORE})[2]
GROWN = [(i, toward(i, tilt)) for i, tilt in ((12, 20), (15, 55), (17, 5), (55, 40), (58, 10), (61, 62), (100, 25), (103, 50), (137, 30), (172, 10),
                                              (175, 45), (178, -15),
                                              (204, 60))]
STAR = (22, toward(22, 30))


def growth(f, p, way, thick, fr):
    """What the sea has put on it: barnacles, a starfish, weed."""
    for j, (i, side) in enumerate(GROWN):
        with f.frame(on_it(way, thick, fr, i, side), turn("z", 40 * j), scale(1.0 + 0.35 * ((j * 0.618) % 1))):
            f.lathe("shell", [(0.105, -0.03), (0.095, 0.03), (0.055, 0.12), (0.04, 0.125), (0.034, 0.07), (0.01, 0.07)], 10, crease=40)
    with f.frame(on_it(way, thick, fr, *STAR), move(0, 0, 0.02)):
        star = [((0.3, 0.105)[k % 2] * math.cos(k * TAU / 10), (0.3, 0.105)[k % 2] * math.sin(k * TAU / 10)) for k in range(10)]
        f.plate("star", star, 0.07)
        for k in range(5):
            q = k * TAU / 5
            f.rivets("shell", [(0.13 * math.cos(q), 0.13 * math.sin(q), 0.035), (0.2 * math.cos(q), 0.2 * math.sin(q), 0.035)], 0.022)
    for j, (i, long, side) in enumerate(((64, 0.95, -0.2), (67, 0.7, 0.25), (109, 0.8, 0.1), (186, 0.75, 0.2), (190, 0.95, -0.1))):
        # It hangs from the side toward the viewer and moves as in a slow tide
        a = way[i] + v(0, -1, 0.35) * thick[i] * 1.05
        s = 0.12 * math.sin(p["weed"] * TAU + j * 1.3)
        low = max(a[2] - long, 0.03)
        k = (a[2] - low) / long
        q = curve([a, a + v(0.05 * side + s * 0.3, -0.12, -0.3 * long * k), a + v(0.25 * side + s, -0.12, -0.65 * long * k),
                   a + v(0.2 * side + 1.8 * s, -0.16, -long * k)], 18)
        with f.passing(np.eye(4), lit=DAY):
            f.ribbon(("weed", "weed2")[j % 2], q, [0.09, 0.17, 0.14, 0.19, 0.03], 0.02, side=(1, -0.5, 0))


def cut(way, fr):
    """The frame of the cut end: x to the right as seen, y up, z out of it."""
    z = unit(way[-1] - way[-7])
    y = unit(v(0, 0, 1) - z * z[2])
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = np.cross(y, z), y, z, way[-1]
    return m


FACE = 0.82  # its radius
BALL = 0.56  # that of the eye


def eye(f, p):
    """The cut through the cable. From the outside: a clamp, the wires that stand off, hemp, gutta-percha, and copper in the middle."""
    f.lathe("clamp", [(0.4, -0.5), (0.52, -0.5), (0.6, -0.34), (FACE - 0.04, -0.16), (FACE, -0.12), (FACE, 0.05), (FACE - 0.05, 0.09),
                      (FACE - 0.1, 0.07)], 48, crease=36)
    for i in range(12):
        a = (i + 0.5) / 12 * TAU
        f.rivets("shell", [(FACE * math.cos(a), FACE * math.sin(a), -0.035)], 0.05, (math.cos(a), math.sin(a), 0))
    # The mane
    stand = p["mane"]
    for i in range(18):
        a = i / 18 * TAU + 0.12
        c, s = math.cos(a), math.sin(a)
        long = (0.62, 0.46, 0.55)[i % 3]
        lift = 0.62 + 0.42 * stand + 0.1 * math.sin(i * 2.4)  # how far from lying back along the cable
        droop = 0.16 * (1 - s) * max(-stand, 0.0)
        at = lambda r, z, y=0.0: v(r * c, r * s - y, z)
        q = curve([at(FACE - 0.03, -0.14), at(FACE + 0.12, -0.16), at(FACE + 0.12 + long * 0.55 * lift, -0.2 - long * 0.42 * (1.3 - lift),
                                                                      droop * 0.5),
                   at(FACE + 0.12 + long * lift, -0.1 - long * 0.7 * (1.3 - lift), droop)], 12)
        f.tube(("iron2", "iron3")[i % 2], q, [0.075, 0.075, 0.066, 0.03], 9)
    f.lathe("hemp", [(FACE - 0.07, 0.05), (FACE - 0.09, 0.1), (BALL + 0.09, 0.12), (BALL + 0.07, 0.08)], 48, crease=60)
    for i in range(26):
        with f.frame(turn("z", i / 26 * 360)):
            f.plate("cord", [(BALL + 0.085, -0.014), (FACE - 0.09, 0.02), (FACE - 0.09, 0.05), (BALL + 0.085, 0.012)], 0.012, 0.118)
    f.lathe("percha", [(BALL + 0.085, 0.08), (BALL + 0.085, 0.14), (BALL + 0.04, 0.17), (BALL - 0.02, 0.16), (BALL - 0.02, 0.05)], 44, crease=60)
    with f.frame(move(0, 0, 0.06), scale(1, 1, 0.5)):
        r = BALL
        ring = lambda a, b, lift, n=6: [((r + lift) * math.sin(q), (r + lift) * math.cos(q)) for q in np.radians(np.linspace(a, b, n))]
        f.lathe("white", ring(89, 1, -0.012, 10), 40, crease=170)
        a, b = p["gaze"]
        with f.frame(turn("y", 38 * a), turn("x", -38 * b)):
            f.lathe("rim", ring(41, 1, -0.004, 6), 32, crease=170)
            wire = p["iris"]
            for i in range(6):
                with f.frame(turn("z", 60 * i + 30), turn("y", 27.5), move(0, 0, r)):
                    f.lathe("copper", [(0.125, -0.02), (0.125, 0.012), (0.1, 0.026), (0.01, 0.034)], 18, crease=60)
            f.lathe("pupil", ring(17.5 * wire, 0.6, 0.02, 5), 26, crease=170)
            f.lathe("dark", ring(max(42 * p["blind"], 0.05), 0.02, 0.075, 6), 28, crease=170)  # it has gone out
            with f.frame(turn("y", -13), turn("x", -13)):
                f.lathe("shine", ring(7, 0.5, 0.045, 3), 14, crease=170)
        shut, slant = p["lid"]
        for mat, turned, cover, lift in (("lead", slant, shut, 0.09), ("lead2", 180.0, p["low"], 0.08)):
            with f.frame(turn("z", turned), LID):
                q = np.radians(np.linspace(-88, 88, 15))
                e = max(180.0 * cover, 0.5)
                f.lathe(mat, [((r + lift) * math.cos(k), (r + lift) * math.sin(k)) for k in q], 20, crease=170, arc=(0.0, e))
                e = math.radians(e)
                f.tube(mat, [((r + lift) * math.cos(k) * math.cos(e), (r + lift) * math.cos(k) * math.sin(e), (r + lift) * math.sin(k)) for k in q],
                       0.035, 8)


# Short, long, short, short, long: where each is in the row, and half its length
SIGNAL = ((0.0, 0.035), (0.075, 0.11), (0.165, 0.035), (0.225, 0.035), (0.3, 0.11))


def signal(f, p, way, thick):
    """It runs up the trunk to the eye."""
    n = len(way)
    fr = np.array(frames(way, (0, 0, 1)))
    for off, half in SIGNAL:
        s = p["signal"] * 1.34 - off
        k = BED - 26 + s * (RISE + 14)
        shown = 0.02 < s < 0.98
        k = min(max(k, 0), n - 2)
        i, x = int(k), k - int(k)
        at, z = way[i] * (1 - x) + way[i + 1] * x, unit(way[i + 1] - way[i])
        r = thick[i] * 1.13
        m = aim(at, z, fr[i, :3, 0]) @ scale(r if shown else NONE, r if shown else NONE, 1.0 if shown else NONE)
        with f.passing(m, lit=DAY @ m):
            f.lathe("glow", [(0.98, -half), (1.06, -half * 0.7), (1.06, half * 0.7), (0.98, half)], 26, crease=50)


def discharge(f, p, m):
    """From the copper to the left edge of the sheet, in jumps."""
    a = p["arc"]
    here = m[:3, 3] + m[:3, 2] * 0.35 - m[:3, 0] * 0.42  # from the rim of the eye, so that the pupil stays in sight
    there = v(-2.62, -1.5, here[2] - 0.25)
    d = there - here
    for mat, wide, y, side in (("spark", 0.085, 0.0, 1), ("shine", 0.034, -0.03, 1), ("spark", 0.036, 0.03, -1)):
        t = np.array([0.0, 0.2, 0.42, 0.6, 0.82, 1.0])
        jump = np.array([0.0, 0.17, -0.17, 0.17, -0.15, 0.0]) * side * (1.0 if side > 0 else 1.5)
        mid = np.stack([here[0] + d[0] * t, here[2] + d[2] * t + jump], 1)
        half = wide * np.array([0.7, 1.0, 1.0, 0.9, 0.8, 0.15])
        way = np.gradient(mid, axis=0)
        across = np.stack([-way[:, 1], way[:, 0]], 1) / np.linalg.norm(way, axis=1)[:, None] * half[:, None]
        pts = np.vstack([mid + across, (mid - across)[::-1]])
        with f.passing(move(0, min(here[1], -1.0) - 0.4 + y, 0) @ turn("x", 90), lit=DAY):
            c = pts.mean(0)
            f.plate(mat, [tuple(c + (q - c) * max(a, NONE)) for q in pts], 0.03)
    k = max(a, NONE)
    with f.passing(move(*there) @ turn("x", 90) @ scale(0.62 * k), lit=DAY):
        f.plate("spark", small.BOLT, 0.05)
        f.plate("shine", [(q[0] * 0.5, q[1] * 0.5) for q in small.BOLT], 0.05, 0.05)


def sea(f, p):
    """It brought some with it."""
    q = p["pool"]
    wavy = lambda c: c * np.stack([*[1 + 0.05 * np.sin(5 * np.arctan2(c[:, 1], c[:, 0]) + 1) + 0.03 * np.sin(9 * np.arctan2(c[:, 1],
            c[:, 0]) + p["weed"] * TAU)] * 2,
                                   np.ones(len(c))], 1)
    for mat, more, h in (("foam", 0.07, 0.012), ("water", 0.0, 0.022), ("water2", -0.42, 0.03)):
        m = move(-0.02, -0.3 - 0.25 * q, 0) @ scale(1.86 + 0.42 * q + more, 1.32 + 0.22 * q + more * 0.7, 1)
        with f.passing(m, lit=DAY @ m), f.shaped(wavy):
            f.lathe(mat, [(1.0, 0.0), (0.985, h), (0.03, h)], 60, crease=30)


def kraken_boss(**pose):
    p = {**REST, **MORE, **pose}
    f = Foe()
    way, thick, fr = cable(p)
    sea(f, p)
    armour(f, way, thick, fr)
    # One more turn inside the topmost, where the arms begin
    q = np.linspace(0, TAU, 33)
    top = way[BED - 1][2]
    for wide, high in ((0.42, 0.13), (0.14, 0.22)):
        f.tube("iron3", np.stack([wide * np.cos(q), wide * np.sin(q), 0 * q + top + high], 1), 0.27, 12, up=(0, 0, 1), caps=False)
    growth(f, p, way, thick, fr)
    m = cut(way, fr)
    with f.frame(m):
        eye(f, p)
    signal(f, p, way, thick)
    for arm in ways(p):
        braid(f, arm, ARMS, 13, 0.9, ("arm", "tape"))
        core(f, arm)
    sparks(f, p)
    discharge(f, p, m)
    return f


ARMS = [0.22, 0.21, 0.19, 0.17, 0.15, 0.13]


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def moved(*by):
    """The trunk at rest with its points moved, from the second on."""
    return tuple(tuple(a + b for a, b in zip(q, d)) for q, d in zip(STANDS, ((0, 0, 0), *by)))


def idle(i):
    """A signal comes up the trunk, short, long, short, short, long, and the eye opens a little when it is there. The arms go round as they do."""
    w = i / 24 * TAU
    s, late = math.sin(w), math.sin(w - 0.8)
    wake = play(i, dict(a=0.0), [(0, {}), (13, {}), (17, dict(a=1.0)), (20, dict(a=0.8)), (24, {})])["a"]
    return {**small.idle(i), "trunk": moved((0.02 * s, 0, 0.0), (0.05 * s, 0, 0.02 * s), (0.06 * s, 0, 0.04 * late), (0.07 * late, 0, 0.05 * late),
                                            (0.08 * late, 0, 0.05 * late)),
            "signal": i / 24, "weed": i / 24, "swell": s, "lid": (0.34 - 0.13 * wake, 14.0), "iris": 1.0 + 0.16 * wake, "mane": 0.16 * late + 0.127}


BEGIN = {**REST, **MORE, **idle(0)}


def clip(base, i, last, poses):
    if i == 0 or i == last and base is not small.fall:
        return BEGIN
    return {**BEGIN, **base(i), **play(i, BEGIN, poses), "weed": i / last if base is not small.fall else i / 24}


def hit(i):
    """The trunk is thrown back, the eye shuts, and the mane stands on end."""
    return clip(small.hit, i, 7, [
        (0, {}), (1, dict(trunk=moved((0.1, 0, 0.0), (0.3, 0, 0.02), (0.46, 0.05, 0.02), (0.52, 0.12, 0.12), (0.5, 0.14, 0.26)), lid=(0.94, -6.0),
                          low=0.2, mane=1.3, sag=0.18)),
        (2, dict(trunk=moved((0.1, 0, 0.0), (0.34, 0, 0.0), (0.54, 0.05, -0.04), (0.6, 0.12, 0.06), (0.56, 0.14, 0.2)), lid=(0.9, -6.0), low=0.2,
                 mane=0.9, sag=0.12)),
        (4, dict(trunk=moved((0, 0, 0), (-0.06, 0, 0.0), (-0.12, 0, 0.0), (-0.16, 0, -0.06), (-0.18, 0, -0.12)), lid=(0.55, 22.0), low=0.12,
                 mane=-0.3, sag=-0.03)),
        (5, dict(lid=(0.3, 24.0), mane=0.3)), (7, {})])


def strike(i):
    """It draws back with the lid down; then three arms and the head go forward together, and what two thousand miles have saved up jumps over."""
    back = dict(trunk=moved((0.08, 0, 0.0), (0.24, 0.04, 0.04), (0.38, 0.1, 0.04), (0.42, 0.16, 0.02), (0.4, 0.18, 0.0)), lid=(0.6, 24.0), low=0.16,
                gaze=(-0.75, -0.05), mane=-0.8,
                swell=2.0, sag=0.05)
    out = dict(trunk=moved((-0.04, 0, 0.0), (-0.2, -0.05, -0.04), (-0.42, -0.2, -0.14), (-0.66, -0.36, -0.26), (-0.86, -0.36, -0.36)),
               lid=(0.03, 0.0), low=0.0, gaze=(-0.55, 0.0),
               mane=1.2, iris=1.25, swell=-1.5)
    p = clip(small.strike, i, 13, [
        (0, {}), (2, {**back, "lid": (0.5, 20.0)}), (5, back), (6, dict(trunk=moved((0, 0, 0), (-0.06, 0, 0.0), (-0.18, -0.1, -0.06),
                                                                                    (-0.3, -0.2, -0.12), (-0.4, -0.2, -0.16)),
                                                                        lid=(0.2, 10.0), low=0.05, gaze=(-0.7, 0.0), mane=0.5)),
        (7, out), (8, {**out, "mane": 1.0}), (9, {**out, "mane": 0.8, "lid": (0.08, 4.0)}),
        (11, dict(trunk=moved((0.02, 0, 0.0), (0.03, 0, 0.0), (0.04, 0, 0.0), (0.04, 0, 0.0), (0.04, 0, 0.02)), lid=(0.46, 14.0), mane=-0.2)),
        (13, {})])
    if i == 12:
        return {k: midway(q, BEGIN[k], 0.5) if k in BEGIN and k != "signal" else q for k, q in p.items()}
    return {**p, "arc": {7: 1.0, 8: 0.82, 9: 0.5}.get(i, 0.0), "signal": {6: 0.62, 7: 0.7, 8: 0.76}.get(i, 0.0)}


def midway(a, b, q):
    """A pose on the way from one to another."""
    return tuple(midway(x, y, q) for x, y in zip(a, b)) if isinstance(a, (tuple, list)) else a + (b - a) * q


def fall(i):
    """The signal stammers and fails. The arms go limp, the trunk sways, and comes down over its own coils; the eye looks up once
    more and goes out."""
    up = dict(trunk=moved((0.02, 0, 0.05), (0.0, 0, 0.12), (-0.04, 0, 0.18), (-0.02, 0.1, 0.22), (0.06, 0.12, 0.34)), lid=(0.0, 0.0), low=0.0,
              gaze=(0.1, 0.3), iris=0.6, mane=1.3, swell=1.5)
    sway = dict(trunk=moved((0.12, 0, 0.0), (0.36, 0, -0.04), (0.56, 0.0, -0.14), (0.6, 0.0, -0.2), (0.56, 0.0, -0.24)), lid=(0.24, -14.0), low=0.05,
                gaze=(0.4, -0.2), iris=1.3, mane=0.1)
    tips = dict(trunk=((0.62, 0.42, 1.6), (0.86, 0.32, 2.05), (0.72, -0.1, 2.6), (0.3, -0.7, 2.72), (-0.16, -1.2, 2.42), (-0.5, -1.62, 2.0)),
                lid=(0.1, -10.0), low=0.0, gaze=(0.0, 0.4),
                iris=1.3, mane=-0.4, sag=0.3)
    down = dict(trunk=((0.62, 0.42, 1.34), (0.92, 0.16, 1.62), (0.8, -0.5, 1.78), (0.42, -1.12, 1.52), (0.02, -1.5, 1.27), (-0.34, -1.82, 1.13)),
                lid=(0.3, -12.0), low=0.1, gaze=(0.1, 0.3),
                iris=1.2, mane=-1.4, sag=1.0, pool=0.4)
    hop = {**down, "trunk": tuple((x, y, z + 0.12 * k / 5) for k, (x, y, z) in enumerate(down["trunk"])), "mane": -0.4, "sag": 0.85, "pool": 0.6,
           "lid": (0.16, -12.0)}
    tired = {**down, "lid": (0.42, -14.0), "low": 0.14, "blind": 0.0, "pool": 0.8, "gaze": (0.0, 0.1)}
    dead = {**down, "lid": (0.6, -16.0), "low": 0.2, "blind": 1.0, "pool": 1.0, "gaze": (0.0, -0.2), "mane": -1.6}
    p = clip(small.fall, i, 15, [(0, {}), (2, up), (3, up), (5.6, sway), (7.4, tips), (9, down), (10, hop), (11, down), (12, tired),
                                 (14, {**dead, "blind": 0.9}), (15, dead)])
    if i == 0:
        return p
    x, y, z = p["at"]
    beat = {1: 0.5, 2: 0.62, 3: 0.4, 4: 0.55, 5: 0.3}.get(i, 0.0)  # it starts again and again and does not arrive
    return {**p, "at": (x, y, 1.8 + (z - 1.8) * 0.55), "signal": beat}


STUFFS = {
    **{k: small.STUFFS[k] for k in ("white", "dark", "pupil", "shine", "spark")},
    **{k: small.STUFFS_CABLE[k] for k in ("percha", "gilt", "water", "water2", "foam")},
    "seam": stuff((36, 52, 66), (12, 18, 28), 1.0, 0.3),
    "iron": stuff((96, 170, 158), (12, 46, 52), 1.0, 0.36),
    "iron2": stuff((150, 210, 184), (20, 62, 62), 1.0, 0.28),
    "iron3": stuff((70, 134, 140), (10, 38, 48), 1.0, 0.4),
    "clamp": stuff((236, 176, 84), (88, 48, 10), 1.0, 0.34),
    "hemp": stuff((250, 222, 166), (96, 64, 34), 0.8, 0.2),
    "cord": stuff((214, 160, 96), (96, 60, 28), 1.0, 0.1, 0.6),
    "rim": stuff((255, 236, 170), (150, 90, 20), 0.9, 0.0, 0.7, True),
    "copper": stuff((250, 128, 62), (112, 32, 6), 1.0, 0.0, 0.8, True),
    "lead": stuff((92, 116, 158), (18, 26, 54), 1.0, 0.3),
    "lead2": stuff((78, 100, 142), (16, 22, 48), 1.0, 0.34),
    "arm": stuff((62, 104, 132), (10, 28, 46), 1.0, 0.36),
    "tape": stuff((246, 206, 142), (96, 58, 24), 1.0, 0.16, 0.0),
    "shell": stuff((255, 240, 226), (110, 76, 72), 0.7, 0.16, 0.8),
    "star": stuff((250, 112, 84), (110, 24, 16), 1.0, 0.2),
    "weed": stuff((108, 158, 62), (26, 48, 12), 1.0, 0.24),
    "weed2": stuff((146, 188, 74), (34, 58, 14), 1.0, 0.2),
    "glow": stuff((255, 232, 120), (160, 84, 6), 1.0, 0.0, 0.9, True),
}
FOES = {"kraken_boss": dict(make=kraken_boss, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(50, 8, 14), boss=True, stuffs=STUFFS,
                            **VIEW)}
