"""Old Copper: a brewing copper is a kettle, and a copper is a policeman. The dome of the kettle is his helmet and its man-hole lid the badge, the pan
under it is his face, and the furnace the pan sits on his brick jaw with the fire door for a mouth. The flue goes up at the back and ends in his whistle.
His jacket is a steam jacket, of blue sheet iron with bolts for buttons, and his truncheon is the paddle that the mash is stirred with.

The body is known as `stand` (hips), the head hangs on it but looks where `face` says, and the helmet sits on the head by itself, so that it can hop,
tip and slide down over his eyes.
"""

from __future__ import annotations

import math

import numpy as np

from kit import TAU, aim, curve, move, scale, stuff, turn, unit, v
from steam import drift, facing, wisp
from still import play, through
from wraith import Wash, grid, spline

# The sheet is the plane of x and z here: x goes to the right as seen, -y comes toward the viewer.
VIEW = dict(yaw=0, raised=8)
SHEET = facing(**VIEW)
NONE = 1e-4

REST = dict(
    hips=(0.3, 0.0, 1.38),
    pan=42.0,  # which way his chest is: from the hero toward the viewer
    lean=-3.0,  # forward
    roll=0.0,  # toward the viewer
    puff=0.0,  # how much air he has taken
    head=(0.0, 0.0, 0.0),  # forward, near, up from the collar
    face=(58.0, 2.0, 0.0),  # which way he looks: toward the viewer, down, and how far the head lies on the near side
    hat=(0.0, 0.0, 0.0),  # the helmet: forward, near, up from where it belongs
    tip=(0.0, 0.0),  # and degrees that it is tipped over his brow, and to the near side
    lids=(0.32, 0.38),  # the far eye and the near one: 0 open, 1 shut
    glance=(-0.5, 0.0),  # the pupils: along and up, -1..1
    brow=(6.0, 0.0),  # above 0 he scowls, in degrees; and how far the brows are raised
    tash=0.0,  # how far the ends of the moustache are lifted
    jaw=62.0,  # degrees that the fire door hangs open
    fire=1.0,  # how high it burns; 0 is out
    flame=0.0,  # turns of the flicker
    far=(-2.15, -0.25, 2.65),  # the hand with the truncheon
    club=(101.0, 6.0),  # which way that points: 90 is up, 180 to the hero; and toward the viewer
    near=(1.56, 1.12, 0.36),  # the other hand, thumb in the belt: forward, near, up from the hips
    loose=0.0,  # 1 when that hand is at `rest_at` in the room
    rest_at=(1.9, -1.4, 0.3),
    palm=0.0,  # 1 when it says stop: palm to the hero, fingers up
    lost=(-2.6, -0.6, 0.2, 0.0),  # where the truncheon is when the hand has let go of it, and 0..1 whether it has
    grip=(1.0, 0.8),  # far and near hand: 1 closed, 0 flat
    feet=((0.92, -0.6), (-0.42, 0.52)),  # near and far heel on the floor
    toes=(0.0, 0.0),  # degrees that the heels are lifted; below 0 it is the toes
    splay=(16.0, -16.0),  # which way the near and the far boot point
    up=(0.0, 0.0),  # how high the feet are
    shriek=0.0,  # 0..1 how far the whistle is heard
    live=0.0,  # above 0 the light is that of the pose, not that of the rest
    steam=(),
)

NECK = 1.72  # from the hips to the collar
BRIM = 2.36  # from the collar to where the helmet sits
JAW = [(0.84, -0.06), (1.02, 0.08), (1.1, 0.5), (1.07, 1.02)]
PAN = [(1.02, 1.04), (1.14, 1.12), (1.22, 1.34), (1.24, 1.66), (1.24, 2.1), (1.2, BRIM)]
COAT = [(1.68, -0.38), (1.76, -0.38), (1.74, -0.24), (1.64, 0.05), (1.62, 0.3), (1.74, 0.62), (1.78, 0.88), (1.66, 1.16), (1.38, 1.44), (1.06, 1.62), (0.92, 1.7)]
LOOK = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)  # a sheet on his front: x to the right as seen, y up, z out


def shown(yes):
    """Solids are never left out, or the drawing of one pose would not fit the next. Hidden ones shrink to a dot."""
    return scale(1.0 if yes else NONE)


def at(m, *q):
    return (m @ v(*q, 1))[:3]


def base(pan):
    """x is forward, y to the right as seen by whoever faces him, which is his near side, and z up."""
    a = math.radians(pan)
    m = np.eye(4)
    m[:3, 0], m[:3, 1] = (-math.cos(a), -math.sin(a), 0), (math.sin(a), -math.cos(a), 0)
    return m


def posed(pan, lean, roll):
    return base(pan) @ turn("x", -roll) @ turn("y", lean)


def bent(a, b, l0, l1, to):
    """The joint between two bars from `a` to `b` that gives toward `to`. Bars that are too short are drawn out."""
    d = b - a
    n = max(np.linalg.norm(d), abs(l0 - l1) + 1e-3)
    if n > (l0 + l1) * 0.999:
        l0, l1 = (q * n / (l0 + l1) / 0.999 for q in (l0, l1))
    w = unit(d)
    k = (l0 * l0 - l1 * l1 + n * n) / (2 * n)
    to = np.array(to, float)
    return a + w * k + unit(to - w * w.dot(to)) * math.sqrt(max(l0 * l0 - k * k, 0.0))


def stand(p):
    return move(*p["hips"]) @ posed(p["pan"], p["lean"], p["roll"])


def wrapped(profile):
    """Lays a sheet round something turned: x along its girth from the middle of the front, y up, z out."""
    r_, z_ = [q[0] for q in profile], [q[1] for q in profile]

    def lay(q):
        r = np.interp(q[:, 1], z_, r_)
        a = q[:, 0] / np.maximum(r, 0.3)
        r = r + q[:, 2]
        return np.stack([r * np.cos(a), r * np.sin(a), q[:, 1]], 1)

    return lay


def band(f, mat, xs, low, top, out, thick=0.03):
    """Something flat on a sheet between two outlines above each other, which may touch."""
    xs = np.asarray(xs, float)
    n = len(xs)
    low, top = np.broadcast_to(low, n), np.broadcast_to(top, n)
    rows = [np.column_stack([xs, y, np.full(n, z)]) for y, z in ((low, out - thick), (low, out), (top, out), (top, out - thick))]
    tri = []
    for r in range(3):
        for i in range(n - 1):
            a, b = r * n + i, (r + 1) * n + i
            tri += [(a, a + 1, b), (a + 1, b + 1, b)]
    return f.add(mat, np.vstack(rows), tri, False)


def oval(rx, ry, n=24, x=0.0, y=0.0):
    a = np.linspace(0, TAU, n, endpoint=False)
    return np.stack([x + rx * np.cos(a), y + ry * np.sin(a)], 1)


def around(f, r, z, n, start=0.0, arc=360.0):
    """Frames round z: x outward."""
    for i in range(n):
        yield f.frame(turn("z", start + arc * i / n) @ move(r, 0, z))


# ---------------------------------------------------------------------------------------------------------------------
# The jacket
# ---------------------------------------------------------------------------------------------------------------------
def coat(f, p):
    """A steam jacket. In the frame of the hips."""
    side = [(r + 0.14 * p["puff"] * math.exp(-(((z - 0.95) / 0.45) ** 2)), z) for r, z in COAT]
    lay = wrapped(side[1:])
    f.lathe("navy", [(side[0][0] - 0.1, -0.3), *side], 56, crease=70)
    f.lathe("deep", [(1.58, -0.33), (0.05, -0.28)], 40)
    # A hem, and the plates it is riveted from
    f.lathe("navy2", [(1.73, -0.4), (1.8, -0.38), (1.79, -0.28), (1.73, -0.26)], 56)
    with f.shaped(lay):
        for a in (-100, -62, 62, 100, 180):
            x = math.radians(a) * 1.68
            zs = np.linspace(-0.24, 1.5, 24)
            f.tube("navy2", np.column_stack([np.full(24, x) * np.interp(zs, (0.9, 1.5), (1, 0.8)), zs, np.full(24, 0.0)]), 0.03, 8)
    for a in (-100, -62, 62, 100):
        for z in (-0.12, 0.62, 0.88, 1.12):
            q = lay(v(math.radians(a - 5) * 1.68, z, 0.0)[None])[0]
            f.rivets("steel", [q], 0.045, (math.cos(math.radians(a - 5)), math.sin(math.radians(a - 5)), 0))
    # Where it is buttoned
    with f.shaped(lay):
        f.tube("navy2", [(0.17, z, 0.0) for z in np.linspace(-0.3, 1.56, 28)], 0.035, 8)
    zs = (-0.14, 0.56, 0.82, 1.08, 1.32)
    for z in zs:
        q = lay(v(0.0, z, 0.0)[None])[0]
        slope = np.interp(z, (0.8, 1.4), (0, 0.75))
        with f.frame(aim(q, (1, 0, slope))):
            f.lathe("gilt", [(0.14, -0.02), (0.145, 0.03), (0.1, 0.09), (0.03, 0.11)], 18)
    # The belt, with the gauge of the kettle for a clasp
    f.lathe("belt", [(1.6, 0.05), (1.7, 0.07), (1.68, 0.31), (1.58, 0.33)], 56)
    for z in (0.09, 0.29):
        f.ring("brass", 1.695, 0.022, segs=56, thin=8)
    with f.frame(move(1.68, 0, 0.2) @ LOOK, scale(1.0)):
        f.lathe("brass", [(0.05, 0.0), (0.33, 0.0), (0.35, 0.06), (0.33, 0.13), (0.28, 0.14), (0.27, 0.1)], 30)
        f.lathe("white", [(0.28, 0.1), (0.02, 0.1)], 28)
        for i in range(7):
            a = math.radians(210 - 40 * i)
            c, s = math.cos(a), math.sin(a)
            f.plate("lake" if i > 4 else "pupil", [(0.17 * c - 0.014 * s, 0.17 * s + 0.014 * c), (0.24 * c - 0.018 * s, 0.24 * s + 0.018 * c),
                    (0.24 * c + 0.018 * s, 0.24 * s - 0.018 * c), (0.17 * c + 0.014 * s, 0.17 * s - 0.014 * c)], 0.01, 0.11)
        with f.frame(move(0, 0, 0.13), turn("z", 200 - 230 * min(max(0.3 + 0.55 * (p["fire"] - 0.6), 0.0), 1.05))):
            f.plate("lake", [(-0.07, -0.03), (0.22, 0.0), (-0.07, 0.03)], 0.012)
        f.lathe("brass", [(0.045, 0.11), (0.045, 0.16), (0.01, 0.16)], 10)
    # The collar, with the strength of the brew where others have a number
    f.lathe("navy2", [(0.8, 1.56), (1.0, 1.56), (1.04, 1.62), (0.99, 1.84), (0.86, 1.84)], 44)
    with f.shaped(wrapped([(1.03, 1.6), (0.99, 1.84)])):
        for mid in (0.62, -0.62):
            for k in range(3):
                x = mid + (k - 1) * 0.17
                for s in (-1, 1):
                    f.beam("gilt", (x - 0.055 * s, 1.63, 0.02), (x + 0.055 * s, 1.78, 0.02), 0.035, 0.035, up=(0, 0, 1))


# ---------------------------------------------------------------------------------------------------------------------
# Arms and legs
# ---------------------------------------------------------------------------------------------------------------------
def glove(f, m, closed, s):
    """A white glove. The bar it holds runs along y through the origin, the wrist is on the side of x, and `s` says on which side the thumb is."""
    with f.frame(m, scale(1.18)):
        f.ball("glove", (0.2, 0, 0.17), (0.27, 0.31, 0.19), 18)
        for i in range(4):
            y = (i - 1.5) * 0.15
            long = (0.17, 0.19, 0.18, 0.15)[i]
            a, q = math.radians(180 - 8), v(0.06, y, 0.24 - 0.02 * abs(i - 1.4))
            pts = [q]
            for _ in range(3):
                q = q + v(math.cos(a), 0, math.sin(a)) * long
                pts.append(q)
                a += math.radians(8 + 70 * closed)
            f.tube("glove", curve(pts, 12), [0.09, 0.095, 0.09, 0.075], 10)
        a = np.radians(np.linspace(0, 130 * closed + 12, 4))
        q = [v(0.2, s * 0.26, 0.1)]
        for w in a[1:]:
            q.append(q[-1] + v(-math.cos(w) * 0.6, s * 0.2 * (1 - closed), -math.sin(w)) * 0.17)
        f.tube("glove", curve(q, 10), [0.1, 0.1, 0.08], 10)
        # Three seams on its back
        for y in (-0.11, 0.0, 0.11):
            f.tube("seam", [(0.32, y, 0.33), (0.2, y, 0.365), (0.06, y, 0.35)], 0.014, 6)


def sleeve(f, m, s, hand, back, closed, bar=None, palm=0.0, stripes=False):
    """An arm from the shoulder of the jacket, `s` 1 is the near one, to `hand`. `back` is where the back of the hand looks, `bar` the way of what it
    holds; the wrist comes from the elbow, wherever that is."""
    root = at(m, -0.05, s * 1.3, 1.24)
    out = m[:3, 1] * s
    give = out * 0.75 - v(0, 0, 1) - m[:3, 0] * 0.3
    wrist = np.array(hand, float)
    for _ in range(3):
        elbow = bent(root, wrist, 1.02, 0.98, give)
        x = unit(elbow - hand)
        if bar is None:
            x = unit(x * (1 - palm) + v(0.2, -0.1, -1.0) * palm)
            z = np.array(back, float) * (1 - palm) + v(0.8, 0.85, 0.0) * palm
            z = unit(z - x * x.dot(z))
        else:
            x = unit(x - bar * bar.dot(x))
            z = unit(np.cross(x, bar))
        g = np.eye(4)
        g[:3, 0], g[:3, 1], g[:3, 2], g[:3, 3] = x, np.cross(z, x), z, hand
        wrist = at(g, 0.5, 0, 0.18)
    way = spline([root - out * 0.2, root + (elbow - root) * 0.5 + out * 0.05, elbow, elbow + (wrist - elbow) * 0.6, wrist], 7)
    f.tube("navy", way, [0.4, 0.44, 0.38, 0.35, 0.31], 22)
    # Shoulder flange, elbow band
    with f.frame(aim(root, out + v(0, 0, 0.35))):
        f.lathe("navy2", [(0.38, -0.08), (0.52, -0.06), (0.52, 0.06), (0.42, 0.13), (0.3, 0.15)], 26)
        for i in range(8):
            a = i / 8 * TAU
            f.rivets("gilt", [(0.47 * math.cos(a), 0.47 * math.sin(a), 0.07)], 0.045)
    d = unit(wrist - elbow)
    with f.frame(aim(wrist - d * 0.12, d)):
        f.lathe("navy2", [(0.3, -0.32), (0.39, -0.3), (0.42, 0.06), (0.3, 0.1)], 26)
        for k in range(3):  # the band of one who is on duty
            z = -0.25 + 0.1 * k
            f.lathe("glove" if stripes else "navy2", [(0.38, z), (0.42 + 0.004 * k, z + 0.004), (0.424 + 0.004 * k, z + 0.05), (0.38, z + 0.054)], 26)
        f.lathe("glove", [(0.26, 0.04), (0.35, 0.05), (0.33, 0.16), (0.2, 0.2)], 22)
    glove(f, g, closed, s)
    return g


HOLD = 0.42  # from the end of the truncheon to the hand


def truncheon(f, hand, d):
    """A mash paddle: turned handle, and a blade with slots that lets the mash through."""
    n = unit(v(0, -1, 0.1) - d * d.dot(v(0, -1, 0.1)))
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = np.cross(d, n), d, n, hand - d * HOLD
    with f.frame(m):
        with f.frame(turn("x", -90)):
            f.lathe("oak", [(0.04, -0.16), (0.15, -0.14), (0.18, -0.04), (0.14, 0.05), (0.09, 0.1), (0.105, 0.3), (0.105, 0.62), (0.085, 0.72), (0.15, 0.78),
                            (0.15, 0.84), (0.1, 0.9), (0.12, 1.1), (0.12, 1.3)], 20, crease=50)
            f.lathe("brass", [(0.1, 1.04), (0.15, 1.05), (0.15, 1.17), (0.1, 1.18)], 20)
        blade = [(0.1, 1.12), (0.27, 1.26), (0.34, 1.5), (0.36, 2.25), (0.3, 2.42), (0.18, 2.5)]
        f.plate("oak", blade + [(-x, y) for x, y in blade[::-1]], 0.15)
        f.plate("copper", [(0.365, 2.1), (0.375, 2.26), (0.31, 2.44), (0.185, 2.52), (-0.185, 2.52), (-0.31, 2.44), (-0.375, 2.26), (-0.365, 2.1)], 0.18)
        for y in (1.46, 1.68, 1.9):
            for z in (-0.08, 0.08):
                f.plate("hole", [(-0.2, y - 0.045), (0.2, y - 0.045), (0.23, y), (0.2, y + 0.045), (-0.2, y + 0.045), (-0.23, y)], 0.012, z)
        # The strap round the wrist
        f.tube("belt", curve([(0.0, 0.0, 0.1), (0.2, -0.12, 0.12), (0.26, -0.45, 0.05), (0.08, -0.62, 0.0), (-0.08, -0.45, 0.02), (0.0, -0.1, 0.0)], 24), 0.03, 8)


def leg(f, p, m, s, foot, toe, up):
    """A piece of pipe with a knee, in a boot that stays where it stands."""
    x, y = foot
    boot = move(x, y, up) @ base(p["pan"] + p["splay"][0 if s > 0 else 1])
    if toe > 0:  # over the ball of the foot, or back on the heel
        boot = boot @ move(0.6, 0, 0) @ turn("y", toe) @ move(-0.6, 0, 0)
    else:
        boot = boot @ move(-0.3, 0, 0) @ turn("y", toe) @ move(0.3, 0, 0)
    ankle = at(boot, 0, 0, 0.5)
    hip = at(m, 0.05, s * 0.7, -0.15)
    knee = bent(hip, ankle, 0.48, 0.46, m[:3, 0] * 0.75 + m[:3, 1] * s * 0.8)
    f.tube("navy", spline([hip, (hip + knee) / 2, knee, (knee + ankle) / 2, ankle], 6), [0.56, 0.54, 0.49, 0.44, 0.4], 22)
    with f.frame(aim(knee, ankle - hip)):
        f.lathe("navy2", [(0.44, -0.07), (0.52, -0.05), (0.52, 0.05), (0.44, 0.07)], 24)
    with f.frame(boot):
        sole = [(-0.36, -0.2), (-0.26, -0.33), (0.3, -0.36), (0.72, -0.34), (0.94, -0.16), (0.94, 0.16), (0.72, 0.34), (0.3, 0.36), (-0.26, 0.33), (-0.36, 0.2)]
        f.plate("sole", sole, 0.14, 0.07)
        f.rivets("steel", [(q, w, 0.0) for q, w in ((-0.2, -0.15), (-0.2, 0.15), (0.3, -0.18), (0.3, 0.18), (0.52, 0.0), (0.72, -0.18), (0.72, 0.18))], 0.05, (0, 0, -1))
        f.plate("welt", [(q * 1.03, w * 1.05) for q, w in sole], 0.04, 0.16)
        f.lathe("boot", [(0.34, 0.14), (0.4, 0.2), (0.37, 0.4), (0.38, 0.62), (0.3, 0.63)], 26)
        f.ball("boot", (0.42, 0, 0.24), (0.52, 0.36, 0.26), 24)
        f.ball("toecap", (0.68, 0, 0.25), (0.29, 0.31, 0.22), 20)
        f.lathe("welt", [(0.36, 0.58), (0.42, 0.6), (0.42, 0.68), (0.36, 0.7)], 26)


# ---------------------------------------------------------------------------------------------------------------------
# The face
# ---------------------------------------------------------------------------------------------------------------------
WIDE, SPRING = 0.48, 0.44  # the mouth: half its width, and where its round part begins


def arch(r, foot, spring, n=15):
    a = np.linspace(0, math.pi, n)
    return [(r, foot), *zip(r * np.cos(a), spring + r * np.sin(a)), (-r, foot)]


def bricks(f):
    """The setting of the pan: courses of brick, with a gap for the fire door."""
    f.lathe("mortar", [(r - 0.04, z) for r, z in JAW], 48, crease=80)
    rng = np.random.default_rng(4)
    r_, z_ = [q[0] for q in JAW], [q[1] for q in JAW]
    rows, n, joint = 6, 17, 0.045
    for k in range(rows):
        lo, hi = (-0.06 + (1.08 * (k + e)) / rows for e in (0, 1))
        lo, hi = lo + joint / 2, hi - joint / 2
        for i in range(n):
            a0, a1 = (i + 0.5 * (k % 2)) / n * TAU, (i + 1 + 0.5 * (k % 2)) / n * TAU
            out, mat = rng.uniform(-0.01, 0.025), ("brick", "brick", "brick2", "brick3")[rng.integers(4)]
            pts = []
            for deep in (0.0, 0.14):
                for z in (lo, hi):
                    r = float(np.interp(z, z_, r_)) + out - deep
                    g = joint / 2 / r
                    pts += [(r * math.cos(a), r * math.sin(a), z) for a in (a0 + g, (a0 + a1) / 2, a1 - g)]
            quads = [(0, 1, 4, 3), (1, 2, 5, 4), (3, 4, 10, 9), (4, 5, 11, 10), (6, 7, 1, 0), (7, 8, 2, 1), (6, 0, 3, 9), (2, 8, 11, 5)]
            f.add(mat, pts, [t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))])


def mouth(f, p):
    """The fire door hangs open like a lower lip, and he always has something hot to say."""
    burns, w = p["fire"] > 0.12, p["flame"] * TAU
    with f.shaped(wrapped(JAW)):
        f.plate("maw", arch(WIDE + 0.04, 0.06, SPRING), 0.02, 0.05)
        with f.frame(shown(burns)):
            f.plate("coal", arch(WIDE, 0.06, SPRING), 0.02, 0.07)
        # Tongues that lean and stretch, one color inside the other. Their light is their own, so they throw no shade
        for mat, k, z in (("ember", 1.0, 0.09), ("fire", 0.74, 0.115), ("glow", 0.46, 0.14)):
            with f.frame(shown(burns)):
                for i in range(4):
                    x = (i - 1.5) * 0.235
                    h = max(p["fire"], 0.1) * k * ((0.62, 0.86, 0.74, 0.56)[i] + 0.09 * math.sin(w + i * 2.1) + 0.05 * math.sin(2 * w + i))
                    h = min(h * 1.12, 0.92)
                    sway, b = 0.06 * math.sin(w + i * 1.3) - 0.03 * (i - 1.5), 0.17 * (0.5 + 0.5 * k)
                    f.plate(mat, [(x + dx + sway * lean, 0.06 + h * up) for dx, lean, up in ((b, 0, 0), (b * 1.05, 0, 0.2), (b * 0.6, 0.4, 0.48),
                                  (b * 0.24, 0.9, 0.78), (0, 1.5, 1), (-b * 0.3, 0.7, 0.7), (-b * 0.7, 0.2, 0.42), (-b * 1.05, 0, 0.2), (-b, 0, 0))],
                            0.015, z + 0.008 * (i % 2))
        f.plate("iron", arch(WIDE + 0.13, 0.0, SPRING) + arch(WIDE, 0.0, SPRING)[::-1], 0.2, 0.1)
        with f.frame(shown(burns)):
            f.plate("ember", arch(WIDE + 0.03, 0.02, SPRING) + arch(WIDE - 0.02, 0.02, SPRING)[::-1], 0.02, 0.2)
        f.rivets("brass", [(s * (WIDE + 0.075), y, 0.2) for s in (-1, 1) for y in (0.1, 0.34)], 0.035)
    with f.frame(move(1.2, 0, 0.05) @ LOOK):
        f.rod("steel", (-WIDE - 0.06, 0, 0), (WIDE + 0.06, 0, 0), 0.06, segs=12)
        with f.frame(turn("x", p["jaw"])):
            lip = arch(WIDE - 0.02, 0.03, 0.12, 13)
            f.plate("iron", lip, 0.07)
            f.plate("hot", arch(WIDE - 0.09, 0.08, 0.1, 13), 0.02, -0.04)
            for x in (-0.18, 0.0, 0.18):
                f.block("hot", (0.07, 0.24, 0.02), (x, 0.26, 0.04))
            with f.frame(move(0, 0.47, 0.03)):
                f.lathe("brass", [(0.05, 0), (0.05, 0.07), (0.09, 0.1), (0.07, 0.17), (0.02, 0.18)], 14)


def hair(f, path, r, folds, k=30, deep=0.13):
    """A tuft of white bristles along a way."""
    p = spline(path, 6)
    n = len(p)
    r = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(r)), r)
    d = np.gradient(p, axis=0)
    z = d / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
    x = np.array([0, 1.0, 0]) - z * z[:, 1:2]
    x /= np.maximum(np.linalg.norm(x, axis=1), 1e-9)[:, None]
    y = np.cross(z, x)
    a = np.linspace(0, TAU, k + 1)[None, :]
    w = r[:, None] * (1 + deep * (np.abs(np.sin(folds * a / 2)) ** 0.7 - 0.6))
    pts = p[:, None] + x[:, None] * (np.cos(a) * w)[..., None] + y[:, None] * (np.sin(a) * w)[..., None]
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    return grid(f, "bristle", pts, far[:, None], a * float(r.mean()), 0.2)


EYES = 20.5  # degrees from the middle of the face to each eye


def eye(f, p, s):
    """A sheet whose z looks out: the white, the pupil, and lids of copper."""
    lid, (gx, gy) = p["lids"][0 if s < 0 else 1], p["glance"]
    scowl, high = p["brow"]
    under = min(max(1 + (p["hat"][2] + 0.45) / 0.15, NONE), 1.0)  # the helmet presses the brows flat when it comes down, or they would come through it
    with f.frame(turn("z", s * EYES) @ move(1.225, 0, 1.68) @ LOOK):
        # Lit as if it stood in front of the brim, which would keep it dark
        with f.turning("z", 0, lit=move(0, -0.6, 3.0)):
            f.plate("deep", oval(0.345, 0.365), 0.04, 0.02)
            f.plate("white", oval(0.305, 0.325), 0.03, 0.05)
            x, y = gx * 0.14, gy * 0.13 - 0.01
            f.plate("pupil", oval(0.135, 0.17, 18, x, y), 0.02, 0.075)
            f.plate("white", oval(0.042, 0.052, 10, x + 0.05, y + 0.07), 0.012, 0.092)
            xs = np.linspace(-0.345, 0.345, 15)
            top = 0.365 * np.sqrt(np.maximum(1 - (xs / 0.345) ** 2, 0)) + 0.01
            cut = 0.365 * (1 - 1.9 * min(max(lid, 0.0), 1.0)) + xs * -s * scowl * 0.012
            edge = np.clip(cut, -top, top)
            band(f, "lid", xs * 1.03, edge, top + 0.012, 0.11, 0.05)
            band(f, "deep", xs * 1.03, np.maximum(edge - 0.035, -top - 0.02), edge + 0.012, 0.118, 0.03)  # lashes
            low = -top + 0.05 + 0.1 * max(lid, 0.0)
            band(f, "lid", xs * 1.03, -top - 0.012, np.minimum(low, edge), 0.105, 0.05)
        # What the years have left under it
        f.tube("copper2", curve([(-0.29, -0.3, 0.03), (0.0, -0.45, 0.06), (0.29, -0.3, 0.03)], 12), 0.035, 8)
    with f.frame(turn("z", s * (EYES + 1)) @ move(1.29, 0, 2.06 + 0.15 * high) @ LOOK @ turn("z", s * scowl) @ scale(s * under, under, under)):
        with f.turning("z", 0, lit=move(0, -0.6, 3.0)):
            hair(f, [(-0.27, -0.06, 0.05), (-0.05, 0.02, 0.1), (0.2, 0.06, 0.1), (0.46, -0.04, 0.02)], [0.05, 0.115, 0.12, 0.02], 7, 24)


def moustache(f, p):
    """Two flue brushes, waxed."""
    t = p["tash"]
    f.ball("bristle", (1.27, 0, 1.12), (0.14, 0.14, 0.12), 16)
    for s in (-1, 1):
        # Along the girth, up, out; the tips curl up and stand clear of the cheeks
        way = [(0.02, 1.15, 0.13), (0.28, 1.12, 0.19), (0.62, 0.95 + 0.05 * t, 0.22), (0.98, 0.92 + 0.14 * t, 0.26), (1.22, 1.13 + 0.22 * t, 0.32),
               (1.2, 1.36 + 0.24 * t, 0.38)]
        q = [((1.1 + z) * math.cos(x / 1.1), s * (1.1 + z) * math.sin(x / 1.1), y) for x, y, z in way]
        hair(f, q, [0.14, 0.215, 0.22, 0.165, 0.09, 0.015], 9)


def head(f, p):
    """From the collar to where the helmet sits, in its own frame."""
    bricks(f)
    f.lathe("copper", PAN, 52, crease=80)
    f.lathe("iron", [(1.04, 0.98), (1.13, 0.99), (1.13, 1.09), (1.04, 1.1)], 48)
    f.lathe("copper2", [(1.18, BRIM), (0.05, BRIM + 0.02)], 40)
    for a in np.arange(-150, 180, 30):
        if abs(a) > 50:
            f.rivets("copper2", [(1.23 * math.cos(math.radians(a)), 1.23 * math.sin(math.radians(a)), 1.92)], 0.045,
                     (math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
    mouth(f, p)
    for s in (-1, 1):
        eye(f, p, s)
    f.ball("nose", (1.35, 0, 1.33), (0.21, 0.2, 0.18), 22)
    moustache(f, p)
    # The lugs it is lifted by do for ears
    for s in (-1, 1):
        with f.frame(turn("z", s * 92) @ move(1.2, 0, 1.55) @ turn("x", 90)):
            f.ring("brass", 0.2, 0.06, segs=28)
        with f.frame(turn("z", s * 92) @ move(1.2, 0, 1.55) @ turn("y", 90)):
            f.lathe("brass", [(0.13, -0.02), (0.13, 0.04), (0.06, 0.07), (0.02, 0.07)], 16)
    # The strap under his chin
    with f.shaped(wrapped([(0.98, -0.06), (1.12, 0.5), (1.2, 1.1), (1.26, 1.6), (1.24, BRIM)])):
        a = np.linspace(-1, 1, 41)
        x = 1.32 * np.sin(a * math.pi / 2) ** 1
        y = 2.24 - 2.22 * np.cos(a * math.pi / 2) ** 0.62
        f.tube("belt", np.column_stack([x, y, np.full(41, 0.03)]), 0.075, 10, flat=0.5, up=(0, 0, 1))


FLUE = 142.0  # where round the pan the flue leaves it


def flue(f, p):
    """Out of the back of the pan and up, with a whistle on its end. Returns where the steam gets out."""
    with f.frame(turn("z", FLUE)):
        f.tube("copper2", spline([(1.0, 0, 1.32), (1.45, 0, 1.34), (1.74, 0, 1.5), (1.84, 0, 1.9), (1.84, 0, 2.5), (1.84, 0, 3.0)], 7), 0.2, 20)
        with f.frame(move(1.27, 0, 1.32) @ turn("y", 90)):
            f.lathe("brass", [(0.2, -0.09), (0.32, -0.08), (0.32, 0.03), (0.2, 0.05)], 24)
        for z in (1.95, 2.92):
            with f.frame(move(1.84, 0, z)):
                f.lathe("brass", [(0.19, -0.07), (0.28, -0.06), (0.28, 0.06), (0.19, 0.07)], 24)
        with f.frame(move(1.84, 0, 3.0)):
            f.lathe("gilt", [(0.12, 0.0), (0.16, 0.05), (0.27, 0.1), (0.27, 0.22), (0.16, 0.24), (0.1, 0.22)], 24)
            f.lathe("hole", [(0.08, 0.2), (0.15, 0.24), (0.15, 0.32), (0.08, 0.36)], 18)
            f.lathe("gilt", [(0.12, 0.35), (0.26, 0.33), (0.28, 0.38), (0.28, 0.78), (0.24, 0.9), (0.12, 0.98), (0.06, 1.0), (0.06, 1.08), (0.1, 1.12), (0.08, 1.2),
                             (0.02, 1.22)], 26)
    return v(1.84 * math.cos(math.radians(FLUE)), 1.84 * math.sin(math.radians(FLUE)), 3.3)


# ---------------------------------------------------------------------------------------------------------------------
# The helmet
# ---------------------------------------------------------------------------------------------------------------------
DOME = [(1.31, 0.0), (1.32, 0.12), (1.31, 0.42), (1.24, 0.82), (1.11, 1.2), (0.91, 1.52), (0.63, 1.76), (0.31, 1.88), (0.05, 1.9)]


def peaked(q):
    """The brim stands out in front and behind, and droops there."""
    a = np.arctan2(q[:, 1], q[:, 0])
    r = np.hypot(q[:, 0], q[:, 1])
    over = np.maximum(r - 1.31, 0)
    c = np.cos(a)
    k = 1 + over * (1.7 * np.where(c > 0, c, 0) ** 2 + 1.0 * np.where(c < 0, c, 0) ** 2) / np.maximum(r, 1e-6)
    return np.stack([q[:, 0] * k, q[:, 1] * k, q[:, 2] - over * (0.3 + 0.9 * np.where(c > 0, c, 0) ** 2 + 1.2 * np.where(c < 0, c, 0) ** 2)], 1)


def helmet(f):
    """The dome of the kettle, in gores. Its frame stands where it sits on the pan."""
    with f.shaped(peaked):
        f.lathe("copper2", [(1.2, 0.0), (1.48, -0.03), (1.51, 0.02), (1.48, 0.06), (1.3, 0.1)], 60)
        f.tube("gilt", [(1.5 * math.cos(a), 1.5 * math.sin(a), 0.02) for a in np.linspace(0, TAU, 61)], 0.045, 8, caps=False)
    f.lathe("copper", DOME, 56, crease=80)
    # A band where the dome is bolted down
    f.lathe("brass", [(1.3, 0.09), (1.36, 0.1), (1.355, 0.36), (1.3, 0.37)], 56)
    for i in range(16):
        a = (i + 0.5) / 16 * TAU
        with f.frame(turn("z", math.degrees(a)) @ move(1.35, 0, 0.23) @ turn("y", 90)):
            f.lathe("iron", [(0.07, 0), (0.07, 0.05), (0.03, 0.07)], 6, smooth=False)
    path = curve([(r + 0.012, z) for r, z in DOME[2:-1]], 26)
    for i in range(8):
        b = (i + 0.5) / 8 * TAU
        f.tube("copper2", [(r * math.cos(b), r * math.sin(b), z) for r, z in path], 0.035, 8)
        half = b + TAU / 16
        f.tube("copper2", [(r * math.cos(half), r * math.sin(half), z) for r, z in path], 0.02, 6)
        for k in (3, 8, 13, 18):
            r, z = path[k]
            c = b + 0.09 / max(r, 0.3)
            f.rivets("copper2", [((r - 0.005) * math.cos(c), (r - 0.005) * math.sin(c), z)], 0.036, (math.cos(c), math.sin(c), 0.25 + 0.6 * z))
    # A rose with a ball on it, where the vapor would go out
    f.lathe("copper2", [(0.6, 1.74), (0.62, 1.8), (0.54, 1.86), (0.4, 1.95)], 28)
    f.lathe("gilt", [(0.46, 1.8), (0.5, 1.85), (0.42, 1.93), (0.2, 1.99), (0.13, 2.04), (0.2, 2.1), (0.22, 2.18), (0.14, 2.28), (0.03, 2.32)], 24)
    for i in range(8):
        a = i / 8 * TAU
        f.ball("gilt", (0.42 * math.cos(a), 0.42 * math.sin(a), 1.89), 0.085, 10)
    # The man-hole lid on a star
    with f.frame(move(1.28, 0, 0.92) @ turn("y", -13) @ LOOK):
        star = [((0.68 if i % 2 == 0 else 0.45) * math.sin(i / 16 * TAU), (0.68 if i % 2 == 0 else 0.45) * math.cos(i / 16 * TAU)) for i in range(16)]
        f.plate("star", star, 0.07, 0.03)
        for i in range(8):
            a = (i + 0.0) / 8 * TAU
            f.plate("edge", [(0.43 * math.sin(a - 0.03), 0.43 * math.cos(a - 0.03)), (0.6 * math.sin(a), 0.6 * math.cos(a)), (0.43 * math.sin(a + 0.03),
                    0.43 * math.cos(a + 0.03))], 0.012, 0.07)
        f.lathe("iron", [(0.4, 0.04), (0.45, 0.07), (0.45, 0.14), (0.37, 0.17), (0.34, 0.12)], 32)
        f.lathe("lid", [(0.37, 0.1), (0.3, 0.13), (0.03, 0.15)], 28)
        f.block("gilt", (0.13, 0.8, 0.09), (0, 0, 0.2), 0.03)
        f.lathe("gilt", [(0.12, 0.2), (0.12, 0.27), (0.06, 0.3), (0.06, 0.36), (0.02, 0.36)], 16)
        with f.frame(move(0, 0, 0.33)):
            f.block("gilt", (0.36, 0.09, 0.08), bevel=0.02)


# ---------------------------------------------------------------------------------------------------------------------
# All of it
# ---------------------------------------------------------------------------------------------------------------------
PUFFS = 9  # clouds that there may be at a time


def pointing(p):
    a, near = (math.radians(q) for q in p["club"])
    return v(math.cos(a) * math.cos(near), -math.sin(near), math.sin(a) * math.cos(near))


def bones(p):
    """The frames of hips, head and helmet, in the room."""
    m = stand(p)
    h = move(*at(m, p["head"][0], p["head"][1], NECK + p["head"][2])) @ posed(p["face"][0], p["face"][1], p["face"][2])
    x, y, z = p["hat"]
    over, side = p["tip"]
    # It tips over the front of its rim, and back over the hind one
    edge = 1.2 if over > 0 else -1.2
    k = h @ move(x, y, BRIM + z) @ move(edge, 0, 0) @ turn("y", over) @ move(-edge, 0, 0) @ turn("x", -side)
    return m, h, k


def copper(**pose):
    p = {**REST, **pose}
    f = Wash()
    f.live = p["live"] > 0
    m, h, k = bones(p)
    with f.frame(m):
        coat(f, p)
    for s, foot, toe, up in zip((1, -1), p["feet"], p["toes"], p["up"]):
        leg(f, p, m, s, foot, toe, up)
    d, far, (*lost, w) = pointing(p), v(*p["far"]), p["lost"]
    sleeve(f, m, -1, far, None, p["grip"][0], bar=unit(d * (1 - w) + v(-0.6, -0.7, 0.3) * w))
    truncheon(f, far * (1 - w) + v(*lost) * w, d)
    w = p["loose"]
    near = at(m, *p["near"]) * (1 - w) + v(*p["rest_at"]) * w
    out = unit(m[:3, 0] * 0.9 + m[:3, 1] * 0.8) * (1 - w) + v(0.1, -0.35, 0.95) * w
    sleeve(f, m, 1, near, out, p["grip"][1], palm=p["palm"], stripes=True)
    with f.frame(h):
        head(f, p)
        whistle = flue(f, p)
    with f.frame(k):
        helmet(f)
    shriek(f, p, at(h, *whistle))
    now = {n: q for n, *q in p["steam"]}
    for n in range(PUFFS):
        x, y, z, right, up, lean, age, size = now.get(n, (0, 0, 1, 0, 0, 0, 0.5, 0.0))
        if x == "whistle":  # what comes out of the flue does so wherever that is
            x, y, z = at(h, *whistle) + v(0.0, -0.1, 0.0)
        far_ = 1 - (1 - age) ** 1.7
        wisp(f, SHEET, drift(SHEET, (x, y, z), right * far_, up * far_), size * min((1 - age) / 0.34, 1.0), age, seed=n, lean=lean)
    return f


def shriek(f, p, where):
    """What the whistle does to the ears: strokes that fly off it."""
    t = p["shriek"]
    on = 0 < t < 1
    with f.frame(move(*(where + v(0, -0.4, 0.2))) @ SHEET, shown(on)):
        for i, a in enumerate((-28, 12, 52, 92, 132, 172, 208)):
            a = math.radians(a)
            r0, r1 = 0.42 + 0.4 * t, 0.42 + 0.4 * t + (0.42 if i % 2 else 0.3) * (1 - 0.6 * t)
            w = 0.055 * (1 - 0.7 * t)
            c, s = math.cos(a), math.sin(a)
            f.plate("sound", [(r0 * c, r0 * s), (r1 * c + w * s, r1 * s - w * c), (r1 * c - w * s, r1 * s + w * c)], 0.02)


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def breath(t):
    """The flue smokes a little all day. At `t` 0 and 1 it is the same."""
    return ((0, "whistle", 0, 0, 0.45, 0.62, 60, (t + 0.35) % 1.0, 0.34), (1, "whistle", 0, 0, 0.6, 0.35, 40, (t + 0.85) % 1.0, 0.3))


def evening(i):
    """He goes down in the knees, stays there a moment, and comes up on his toes."""
    return through([(0, 0.0), (2, 0.0), (8, 1.0), (11, 1.0), (16, -0.3), (18, -0.3), (22, 0.0), (24, 0.0)], i % 24)


def idle(i):
    """Evening all."""
    d, late = evening(i), evening(i - 1.5)
    w = i / 24 * TAU
    x, y, z = REST["hips"]
    fx, fy, fz = REST["far"]
    blink = {20: 0.6, 21: 1.0, 22: 0.6}.get(i)
    a, b = REST["lids"]
    return dict(
        hips=(x, y, z - 0.42 * d), lean=REST["lean"] + 3.0 * d, far=(fx, fy, fz - 0.42 * late), club=(REST["club"][0] + 7 * late, REST["club"][1]),
        head=(0.0, 0.0, -0.05 * late), face=(REST["face"][0], REST["face"][1] - 2.0 * late, 0.0), hat=(0.0, 0.0, 0.05 * max(late - d, 0)),
        lids=(blink or a - 0.14 * max(d, 0), blink or b - 0.16 * max(d, 0)), brow=(REST["brow"][0] - 5 * d, 0.55 * max(d, 0)), tash=0.5 * max(late, 0),
        toes=(30 * max(-d, 0), 30 * max(-d, 0)), flame=i / 24 * 2, jaw=REST["jaw"] + 5 * math.sin(w), steam=breath(i / 24),
    )


START = {**REST, **idle(0)}


def act(i, last, poses, **fixed):
    """Frame `i` on the way through `poses`, lit as it then stands."""
    p = {**START, **play(i, START, poses, **fixed)}
    p["steam"] = (*breath(i / last), *(q for q in fixed.get("steam", ()) if q[0] > 1 and 0 < q[7] < 1))
    return {**p, "live": 1.0 if i else 0.0, "flame": fixed.get("flame", 3 * i / last)}


def gone(i, first, last):
    """How far a cloud is on its way that lives from one frame to another."""
    return (i - first) / (last - first)


def hit(i):
    """The lid jumps off the boil, and comes down crooked."""
    x, y, z = START["hips"]
    blow = dict(hips=(x + 0.14, y, z - 0.18), lean=-11.0, head=(-0.1, 0.0, 0.0), face=(64.0, -11.0, 4.0), hat=(-0.08, 0.0, 0.17), tip=(-14.0, 3.0),
                lids=(1.0, 1.0), brow=(18.0, 0.2), tash=1.8, jaw=105.0, fire=1.25, far=(-1.75, -0.1, 3.2), club=(78.0, 6.0), toes=(-16.0, 0.0),
                near=(1.8, 1.5, 0.9), grip=(1.0, 0.1))
    top = {**blow, "hips": (x + 0.16, y, z - 0.4), "lean": -7.0, "hat": (-0.06, 0.0, 0.4), "tip": (-9.0, 4.0), "jaw": 96.0, "toes": (0.0, 0.0),
           "lids": (0.1, 1.0), "glance": (-0.1, 1.0)}
    down = dict(hips=(x + 0.18, y, z - 0.26), lean=3.0, face=(58.0, 9.0, -3.0), hat=(0.06, 0.0, -0.3), tip=(9.0, 4.0), lids=(0.7, 0.8),
                brow=(10.0, -0.6), tash=-0.8, jaw=28.0, fire=0.75, far=(-2.0, -0.25, 2.45), club=(112.0, 6.0))
    glare = dict(hips=(x + 0.06, y, z - 0.08), lean=0.0, hat=(0.02, 0.0, -0.08), tip=(3.0, 2.0), lids=(0.45, 0.5), brow=(20.0, -0.4), tash=-0.3, jaw=50.0,
                 near=(1.6, 1.16, 0.4))
    puffs = [(n, a, b, c, right, up, lean, gone(i, 0.4, last), size) for n, a, b, c, right, up, lean, last, size in (
        (2, -0.75, -0.9, 5.25, -1.1, 0.35, 160, 5.4, 0.62), (3, 1.75, -0.7, 5.3, 0.75, 0.5, 20, 5.8, 0.6), (4, 0.5, -1.2, 5.3, 0.3, 0.8, 60, 5.0, 0.42))]
    return act(i, 7, [(0, {}), (1, blow), (2, top), (4, down), (5, glare), (7, {})], steam=puffs, flame=2 * i / 7)


def strike(i):
    """A blast on the whistle, a hand up: stop! And then the truncheon."""
    x, y, z = START["hips"]
    near, far = START["feet"]
    air = dict(hips=(x + 0.1, y, z + 0.06), lean=-7.0, puff=1.0, face=(57.0, -7.0, 0.0), hat=(0.0, 0.0, 0.06), lids=(0.05, 0.05), brow=(-6.0, 0.9),
               tash=1.0, jaw=20.0, fire=0.7, toes=(18.0, 18.0))
    stop = dict(hips=(x + 0.16, y, z - 0.12), lean=-4.0, puff=0.5, face=(52.0, 1.0, -3.0), lids=(0.2, 0.22), brow=(20.0, -0.1), glance=(-0.9, 0.0),
                tash=0.8, jaw=84.0, fire=1.2, loose=1.0, rest_at=(-1.55, -1.75, 3.15), palm=1.0, grip=(1.0, 0.0), far=(-2.05, 0.3, 3.7),
                club=(88.0, 4.0))
    wind = {**stop, "hips": (x + 0.38, y, z - 0.18), "lean": -11.0, "puff": 0.9, "far": (-1.75, 0.45, 4.6), "club": (74.0, 2.0), "jaw": 40.0,
            "rest_at": (-1.35, -1.8, 2.9), "face": (50.0, -3.0, -5.0)}
    swing = {**stop, "hips": (x - 0.25, y, z - 0.02), "lean": 8.0, "puff": 0.2, "far": (-2.45, -0.3, 4.2), "club": (126.0, 8.0), "jaw": 80.0,
             "rest_at": (-0.2, -1.9, 2.5), "palm": 0.3, "grip": (1.0, 0.5), "feet": ((near[0] - 0.1, near[1]), (far[0] - 0.7, far[1])),
             "up": (0.0, 0.34), "toes": (20.0, -12.0)}
    land = dict(hips=(x - 0.7, y, z - 0.14), lean=17.0, puff=0.0, face=(54.0, 0.0, -4.0), head=(0.1, 0.0, 0.0), hat=(0.05, 0.0, 0.1), tip=(4.0, 0.0),
                lids=(0.0, 0.0), brow=(26.0, -0.2), glance=(-0.9, -0.2), tash=1.6, jaw=112.0, fire=1.3, far=(-2.45, -0.75, 2.45), club=(189.0, 10.0),
                loose=1.0, rest_at=(1.4, -1.55, 2.1), palm=0.0, grip=(1.0, 0.8), feet=((near[0] - 0.3, near[1] + 0.1), (far[0] - 1.2, far[1])),
                toes=(26.0, 0.0))
    held = {**land, "hips": (x - 0.74, y, z - 0.2), "far": (-2.42, -0.72, 2.6), "club": (178.0, 10.0), "hat": (0.0, 0.0, 0.0), "jaw": 92.0, "fire": 1.1}
    back = dict(hips=(x - 0.4, y, z - 0.08), lean=5.0, lids=(0.3, 0.36), brow=(14.0, 0.0), far=(-2.35, -0.4, 2.75), club=(132.0, 7.0), jaw=60.0,
                loose=0.35, rest_at=(0.6, -1.6, 2.0), feet=((near[0] - 0.2, near[1]), (far[0] - 0.5, far[1])), up=(0.0, 0.22), toes=(10.0, -8.0))
    p = act(i, 13, [(0, {}), (1, air), (3, stop), (5, wind), (6, swing), (7, land), (9, held), (11, back), (13, {})], flame=4 * i / 13, steam=[
        (n, "whistle", 0, 0, right, up, lean, gone(i, first, last), size) for n, right, up, lean, first, last, size in (
            (2, 0.3, 0.55, 60, 1.2, 7.0, 0.66), (3, -0.8, 0.4, 150, 1.4, 7.8, 0.78), (4, 0.1, 0.55, 80, 2.2, 8.4, 0.5))])
    p["shriek"] = {2: 0.15, 3: 0.4, 4: 0.68, 5: 0.9}.get(i, 0.0)
    return p


def fall(i):
    """His fire goes out. He sits down, the helmet comes down over his eyes, and the whistle has one last sigh."""
    x, y, z = START["hips"]
    near, far = START["feet"]
    shock = dict(hips=(x + 0.14, y, z - 0.1), lean=-9.0, face=(63.0, -9.0, 4.0), hat=(-0.06, 0.0, 0.17), tip=(-11.0, 3.0), lids=(0.0, 0.0), brow=(-20.0, 1.0),
                 glance=(-0.4, 0.3), tash=1.6, jaw=110.0, fire=1.3, far=(-1.95, -0.1, 3.3), club=(70.0, 6.0), near=(2.0, 1.6, 1.1), grip=(0.4, 0.0),
                 toes=(20.0, 20.0))
    sway = dict(hips=(x - 0.12, y, z - 0.2), lean=7.0, face=(56.0, 14.0, -8.0), hat=(0.05, 0.0, 0.0), tip=(5.0, -4.0), lids=(0.1, 0.12), brow=(-24.0, 0.6),
                glance=(0.0, -0.9), tash=-0.6, jaw=78.0, fire=0.55, far=(-1.9, -0.6, 2.2), near=(1.9, 0.5, 0.95), grip=(0.0, 0.1), toes=(0.0, 0.0))
    reel = dict(hips=(x + 0.4, y + 0.1, z - 0.3), lean=-9.0, face=(62.0, -6.0, 9.0), hat=(-0.05, 0.0, 0.1), tip=(-6.0, 5.0), lids=(0.3, 0.36),
                brow=(-24.0, 0.6), glance=(0.4, 0.8), tash=-1.2, jaw=88.0, fire=0.4, far=(-1.8, -0.3, 2.3), loose=0.6, rest_at=(2.4, -1.2, 1.9),
                grip=(0.0, 0.0), toes=(-14.0, -14.0))
    sat = dict(hips=(x + 0.62, y + 1.05, 0.42), lean=-3.0, face=(58.0, 14.0, 4.0), head=(0.06, 0.0, -0.1), hat=(0.0, 0.0, 0.5), tip=(-6.0, 5.0),
               lids=(0.7, 0.75), brow=(-22.0, 0.2), glance=(0.0, -0.6), tash=-2.0, jaw=100.0, fire=0.2, far=(-1.35, 0.1, 1.25), loose=1.0,
               rest_at=(2.45, -0.3, 0.42), grip=(0.3, 0.1), feet=((-0.12, -0.74), (-1.2, 0.26)), toes=(-72.0, -64.0), up=(0.12, 0.1), splay=(-24.0, -30.0))
    blind = {**sat, "hips": (x + 0.62, y + 1.05, 0.4), "face": (57.0, 6.0, 0.0), "hat": (0.05, 0.0, -0.74), "tip": (4.0, 4.0), "lids": (1.0, 1.0), "brow": (0.0, 0.0), "jaw": 60.0,
             "fire": 0.0, "tash": -2.6, "head": (0.04, 0.0, -0.16)}
    bob = {**blind, "hat": (0.04, 0.0, -0.58), "jaw": 40.0, "face": (57.0, 10.0, 2.0)}
    done = {**blind, "jaw": 14.0, "face": (57.0, 12.0, 6.0), "hat": (0.05, 0.0, -0.76), "tip": (6.0, 6.0), "tash": -3.0}
    fly = {1: None, 2: (-2.4, -0.4, 3.5, 30.0), 3: (-2.75, -0.5, 3.1, -40.0), 4: (-3.0, -0.6, 2.2, -110.0), 5: (-2.4, -0.7, 0.85, -160.0),
           6: (-2.1, -0.75, 0.5, -187.0), 7: (-1.95, -0.75, 0.22, -181.0)}
    clouds = [(n, a, b, c, right, up, lean, gone(i, first, last), size) for n, a, b, c, right, up, lean, first, last, size in (
        (2, -0.7, -1.4, 3.7, -1.2, 0.5, 150, 1.4, 8.0, 0.62), (3, -0.4, -1.5, 3.5, -0.95, 1.1, 130, 3.2, 10.0, 0.66), (4, 1.4, -0.9, 4.9, 0.9, 0.6, 30, 0.6, 7.0, 0.6),
        (5, -0.2, -1.4, 2.4, -1.0, 0.9, 140, 7.4, 14.0, 0.66), (6, -0.5, -1.4, 2.2, -1.1, 1.5, 120, 8.8, 15.0, 0.5))]
    clouds += [(7, "whistle", 0, 0, 0.35, 0.95, 70, gone(i, 10.5, 19.0), 0.5)]
    p = act(i, 15, [(0, {}), (1, shock), (3, sway), (5, reel), (8, sat), (10, blind), (11, bob), (12, done), (15, done)], steam=clouds, flame=4 * i / 15)
    if i >= 2:  # it has turned over once by the time it lies there
        *lost, deg = fly.get(i, (*fly[7][:3], fly[7][3]))
        p["lost"], p["club"] = (*lost, 1.0), (deg, 6.0 if i < 6 else 0.0)
    if i:
        p["steam"] = tuple(q for q in p["steam"] if q[0] > 1 or i < 4)
    return p


STUFFS = {
    "navy": stuff((66, 104, 186), (12, 18, 54), 1.0, 0.42),
    "navy2": stuff((48, 72, 142), (10, 14, 44), 1.0, 0.45),
    "belt": stuff((66, 56, 76), (16, 12, 22), 1.0, 0.35),
    "glove": stuff((255, 247, 228), (92, 78, 84), 0.7, 0.22, 0.85),
    "seam": stuff((150, 132, 140), (70, 58, 70), 1.0, 0.0, 0.3),
    "boot": stuff((92, 92, 124), (20, 18, 34), 1.0, 0.45),
    "sole": stuff((150, 104, 84), (52, 28, 24), 1.0, 0.35),
    "toecap": stuff((168, 176, 206), (34, 34, 58), 1.0, 0.25),
    "welt": stuff((214, 170, 112), (84, 50, 24), 1.0, 0.1, 0.6),
    "brick": stuff((204, 92, 64), (84, 26, 18), 1.0, 0.42),
    "brick2": stuff((176, 70, 52), (74, 20, 16), 1.0, 0.45),
    "brick3": stuff((228, 124, 84), (92, 34, 18), 1.0, 0.35),
    "mortar": stuff((226, 192, 158), (98, 60, 44), 0.9, 0.3, 0.6),
    "hot": stuff((255, 120, 44), (120, 30, 6), 1.0, 0.0, 0.7, True),
    "ember": stuff((255, 146, 40), (150, 44, 6), 1.0, 0.0, 0.5, True),
    "fire": stuff((255, 208, 84), (190, 96, 10), 1.0, 0.0, 0.35, True),
    "glow": stuff((255, 244, 176), (200, 130, 30), 0.9, 0.0, 0.25, True),
    "deep": stuff((52, 28, 34), (18, 8, 14), 1.0, 0.0, 0.6),
    "white": stuff((255, 252, 240), (90, 70, 66), 0.5, 0.0, 0.5),
    "pupil": stuff((26, 20, 34), (12, 8, 16), 1.0, 0.0, 0.4),
    "lid": stuff((226, 120, 72), (84, 28, 12), 1.0, 0.25, 0.8),
    "nose": stuff((250, 122, 84), (104, 28, 16), 1.0, 0.35),
    "bristle": stuff((255, 248, 232), (96, 74, 72), 0.6, 0.3, 0.8),
    "star": stuff((226, 234, 244), (50, 56, 84), 0.9, 0.2),
    "edge": stuff((120, 130, 160), (40, 44, 70), 1.0, 0.0, 0.3),
    "sound": stuff((255, 238, 176), (120, 84, 40), 0.7, 0.0, 0.6, True),
}

FOES = {"copper": dict(make=copper, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(108, 18, 52), stuffs=STUFFS, hand=["--glow", 0], **VIEW)}
