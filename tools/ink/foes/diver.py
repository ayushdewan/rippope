"""The Vitriol Diver: the lead chamber of the acid works, on legs. A suit of beaten sheet lead, soldered along its seams and patched where the acid
came through, with nobody in it: what looks out of the round window is the gas. He keeps one hand on the valve in his chest; the other has the hose.

Everything of sheet lead is a `Skin`: a hollow shell known at every place along it and around it, so that seams, patches and fittings stay where they
were soldered, however it is dented, and it can buckle and fold up when the gas has left it.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from kit import TAU, aim, curve, move, scale, stuff, turn, unit, v
from steam import drift, facing, wisp
from still import play, through
from wraith import Wash, grid, spline

# The sheet is the plane of x and z here: x goes to the right as seen, -y comes toward the viewer.
VIEW = dict(yaw=0, raised=8)
SHEET = facing(**VIEW)
NONE = 1e-5

REST = dict(
    hips=(0.1, 0.0, 1.62),
    pan=44.0,  # which way he stands: from the hero toward the viewer
    lean=7.0,  # forward
    roll=0.0,
    # The trunk from the crotch to the neck: forward, up from the hips, half width, half depth
    trunk=((0.0, -0.5, 0.86, 0.74), (0.02, 0.0, 1.2, 1.0), (0.08, 0.62, 1.4, 1.16), (0.06, 1.3, 1.46, 1.14), (0.0, 1.9, 1.36, 1.0),
           (-0.02, 2.24, 1.02, 0.86), (-0.02, 2.42, 0.78, 0.74)),
    head=(0.16, 0.0, 2.98),  # forward, near, up from the hips
    face=(54.0, -5.0, 0.0),  # which way the window looks: toward the viewer, up, and how far the head lies on its side
    rim=(-8.0, 1.0),  # the near hand: where on the rim of the wheel, in degrees from the right, and 0..1 whether it is there, or else at
    near=(-0.3, -1.72, 2.92),
    back=((-0.65, -0.7, 0.1), (0.8, -0.35, -0.25)),  # which way its back and its wrist are then
    far=(-2.0, 0.25, 2.5),
    feet=((0.86, -0.78), (-0.72, 0.42)),
    toes=(0.0, 0.0),  # degrees that the boots are lifted at the heel
    aim=(186.0, 4.0),  # which way the horn points: 180 is to the hero, more is down; and toward the viewer
    # The hose from the back of the helmet to the horn; the ends are where these are
    hose=((1.95, 0.75, 4.6), (2.3, 0.3, 2.95), (2.05, -0.6, 1.0), (1.3, -1.9, 0.18), (-0.5, -2.1, 0.17), (-1.35, -1.3, 0.3), (-1.0, -0.5, 1.2)),
    pulse=(0.0, 0.0),  # a bulge in the hose: where, and how large
    valve=0.0,  # degrees the wheel is turned
    grip=(1.0, 1.0),  # near and far hand: 1 closed round something, 0 flat
    needle=0.0,
    air=1.0,  # how full the suit is
    whirl=0.0,  # turns of the gas behind the glass
    gas=1.0,  # how much of it is left
    eyes=(1.0, 14.0),  # how far they are open, and the angle of the brows
    mouth=0.25,
    live=0.0,  # above 0 the light is that of the pose, not that of the rest
    steam=(),
)


def shown(yes):
    """Solids are never left out, or the drawing of one pose would not fit the next. Hidden ones shrink to a dot."""
    return scale(1.0 if yes else NONE)


def at(m, *q):
    return (m @ v(*q, 1))[:3]


def bent(a, b, l0, l1, to):
    """The joint between two bars from `a` toward `b` that gives toward `to`, and where the second bar ends."""
    d = b - a
    n = min(max(np.linalg.norm(d), abs(l0 - l1) + 1e-3), (l0 + l1) * 0.9995)
    w = unit(d)
    k = (l0 * l0 - l1 * l1 + n * n) / (2 * n)
    to = np.array(to, float)
    return a + w * k + unit(to - w * w.dot(to)) * math.sqrt(max(l0 * l0 - k * k, 0.0)), a + w * n


# ---------------------------------------------------------------------------------------------------------------------
# Sheet lead
# ---------------------------------------------------------------------------------------------------------------------
class Skin:
    """A shell around a line. `c` are the places on the line, `x` and `y` the two half axes at each of them; `square` 2 is round, more is a box.
    A place on it is `u`, 0..1 along, and `a` around in degrees: 0 along x, 90 along y."""

    def __init__(self, c, x, y, square=2.0, buckle=0.0, seed=0):
        self.c, self.x, self.y, self.square, self.buckle, self.seed = np.array(c), np.array(x), np.array(y), square, buckle, seed
        self.n = len(self.c)

    def at(self, u, a, out=0.0):
        u, a = np.broadcast_arrays(np.asarray(u, float), np.radians(np.asarray(a, float)))
        k = np.arange(self.n) / (self.n - 1)
        pick = lambda q: np.stack([np.interp(u, k, q[:, j]) for j in range(3)], -1)
        c, s = np.cos(a), np.sin(a)
        r = (np.abs(c) ** self.square + np.abs(s) ** self.square) ** (-1 / self.square)
        x, y = pick(self.x), pick(self.y)
        # Beaten by hand, so it is nowhere quite even
        e = self.seed
        dent = 0.014 * np.sin(3 * a + 7 * u + e) + 0.012 * np.sin(5 * a - 11 * u + 2 * e) + 0.01 * np.sin(2 * a + 17 * u + 3 * e)
        # Empty, it folds like a paper lantern, but not evenly
        fold = np.abs(((u * 4.5 + 0.1 * np.sin(2 * a + e) + 0.06 * np.sin(5 * a)) % 1.0) * 2 - 1) - 0.5
        w = r * (1 + dent + self.buckle * 0.42 * fold)
        p = pick(self.c) + x * (c * w)[..., None] + y * (s * w)[..., None]
        if np.any(out):
            n = x * (c / np.maximum(np.linalg.norm(x, axis=-1), 1e-6) ** 1)[..., None] + y * (s / np.maximum(np.linalg.norm(y, axis=-1), 1e-6))[...,
                None]
            n = n / np.maximum(np.linalg.norm(n, axis=-1), 1e-6)[..., None]
            p = p + n * np.asarray(out, float)[..., None]
        return p

    def draw(self, f, mat, rows=33, cols=48, u=(0.0, 1.0), a=(0.0, 360.0), out=0.0, part=None):
        us, as_ = np.linspace(*u, rows), np.linspace(*a, cols + 1)
        pts = self.at(us[:, None], as_[None, :], out)
        far = np.linalg.norm(np.diff(self.c, axis=0), axis=1).sum()
        size = float(np.linalg.norm(self.x, axis=1).mean())
        return grid(f, mat, pts, (us * far)[:, None], (np.radians(as_) * size)[None, :], 1.0, seam=abs(a[1] - a[0]) > 359, part=part)

    def frame(self, u, a, up=(0, 0, 1)):
        """A frame on it: z out of the shell, y up, x to the right as seen from outside."""
        p, d = self.at(u, a), 0.02
        n = np.cross(self.at(u, a + 4) - self.at(u, a - 4), self.at(min(u + d, 1), a) - self.at(max(u - d, 0), a))
        z = unit(n)
        z = z if z.dot(p - np.array([np.interp(u, np.arange(self.n) / (self.n - 1), self.c[:, j]) for j in range(3)])) > 0 else -z
        x = unit(np.cross(up, z))
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(z, x), z, p
        return m


def seam(f, skin, u, a, r=0.05, n=40, mat="solder", lumps=5.0):
    """A run of solder from one place on a shell to another: a flat, uneven bead."""
    t = np.linspace(0, 1, n)
    pts = skin.at(u[0] + (u[1] - u[0]) * t, a[0] + (a[1] - a[0]) * t, 0.012)
    f.tube(mat, pts, r * (1 + 0.22 * np.sin(t * lumps * TAU) + 0.12 * np.sin(t * lumps * 2.7 * TAU + 1)), 8, caps=abs(a[1] - a[0]) < 359)


def patch(f, skin, u, a, r=0.04):
    """A square of newer lead over a hole, soldered down all round."""
    skin.draw(f, "lead2", 7, 7, u, a, 0.03)
    loop = [(u[0], a[0]), (u[0], a[1]), (u[1], a[1]), (u[1], a[0]), (u[0], a[0])]
    t = np.linspace(0, 4, 45)
    us, as_ = (np.interp(t, range(5), [q[k] for q in loop]) for k in (0, 1))
    f.tube("solder", skin.at(us, as_, 0.025), r * (1 + 0.2 * np.sin(t * 9)), 8)


def sleeve(way, radii, side, flat=1.0, step=9, **more):
    """A limb of sheet lead along places; `side` is the way its broad side keeps to, and `flat` how thick it is across that."""
    p = spline(way, step)
    d = np.gradient(p, axis=0)
    z = d / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
    x = np.array(side, float) - z * (z @ np.array(side, float))[:, None]
    x /= np.maximum(np.linalg.norm(x, axis=1), 1e-9)[:, None]
    r = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(radii)), radii)[:, None]
    return Skin(p, x * r, np.cross(z, x) * r * flat, **more)


# ---------------------------------------------------------------------------------------------------------------------
# The suit
# ---------------------------------------------------------------------------------------------------------------------
def stand(p):
    """The frame of the hips: x forward, y to his far side as seen by the viewer, z up. The near side is -y."""
    pan = math.radians(p["pan"])
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 3] = (-math.cos(pan), -math.sin(pan), 0), (math.sin(pan) * -1, math.cos(pan), 0), p["hips"]
    m[:3, 1] = np.cross((0, 0, 1), m[:3, 0]) * -1  # to the far side
    return m @ turn("x", p["roll"]) @ turn("y", p["lean"])


def body(p):
    m = stand(p)
    q = spline([(x, z, w, d) for x, z, w, d in p["trunk"]], 8)
    c = np.stack([at(m, x, 0, z) for x, z, _, _ in q])
    # Along x of the shell is forward, along y the near side
    return m, Skin(c, m[:3, 0][None] * q[:, 3:4], -m[:3, 1][None] * q[:, 2:3], 3.0, (1 - p["air"]), 1.0)


def trunk(f, p, m, skin):
    skin.draw(f, "lead", 49, 60)
    # Seams around, and down the corners as on the walls of the chamber
    for u, r in ((0.16, 0.055), (0.86, 0.06)):
        seam(f, skin, (u, u), (0, 360), r, 70, lumps=17)
    for a in (48, 132, 228, 312):
        seam(f, skin, (0.16, 0.86), (a, a), 0.05, 40, lumps=7)
    seam(f, skin, (0.5, 0.5), (48, 132), 0.045, 24)
    # Sheets of another casting
    for u, a in (((0.17, 0.49), (50, 130)), ((0.5, 0.85), (-130, -50)), ((0.17, 0.5), (134, 226))):
        skin.draw(f, "lead3", 14, 14, u, a, 0.006)
    patch(f, skin, (0.24, 0.42), (66, 106))
    patch(f, skin, (0.62, 0.74), (96, 122), 0.035)
    # The collar that the head is bolted to
    low = m @ move(p["trunk"][-1][0], 0, p["trunk"][-1][1] - 0.08)
    with f.frame(low):
        f.lathe("lead2", [(0.7, -0.1), (1.0, -0.1), (1.06, -0.05), (1.06, 0.07), (0.98, 0.12), (0.7, 0.12)], 40)
        for i in range(10):
            a = (i + 0.5) / 10 * TAU
            with f.frame(move(0.93 * math.cos(a), 0.93 * math.sin(a), 0.12)):
                f.lathe("brass", [(0.09, 0), (0.09, 0.07), (0.05, 0.13), (0.02, 0.13)], 10)


GRIPS = 0.52  # radius of the valve wheel


def valve(f, p, skin):
    """The wheel in his chest on its stuffing box, and the gauge beside it."""
    m = skin.frame(0.55, 0.0)
    with f.frame(m):
        f.lathe("lead2", [(0.44, -0.06), (0.46, 0.03), (0.38, 0.09), (0.26, 0.1)], 28)
        for i in range(6):
            a = i / 6 * TAU
            f.rivets("solder", [(0.36 * math.cos(a), 0.36 * math.sin(a), 0.07)], 0.05)
        f.lathe("brass", [(0.26, 0.06), (0.26, 0.2), (0.15, 0.26), (0.15, 0.36), (0.07, 0.38), (0.07, 0.6), (0.02, 0.6)], 22)
        with f.frame(move(0, 0, 0.5)), f.spinning("z", p["valve"]):
            f.ring("wheel", GRIPS, 0.08, segs=40)
            for i in range(5):
                a = i / 5 * TAU
                c, s = math.cos(a), math.sin(a)
                f.tube("wheel", [(0.1 * c, 0.1 * s, 0), (GRIPS * c, GRIPS * s, 0)], 0.05, 10)
            f.lathe("brass", [(0.05, -0.07), (0.15, -0.07), (0.15, 0.08), (0.08, 0.13), (0.02, 0.13)], 18)
    with f.frame(skin.frame(0.72, 40.0), scale(1.15)):
        f.lathe("brass", [(0.05, -0.04), (0.27, -0.04), (0.29, 0.02), (0.29, 0.11), (0.25, 0.14), (0.23, 0.1)], 28)
        f.lathe("paper", [(0.24, 0.09), (0.02, 0.09)], 24)
        for i in range(7):
            a = math.radians(210 - 40 * i)
            c, s = math.cos(a), math.sin(a)
            f.plate("lake" if i > 4 else "ink", [(0.15 * c - 0.013 * s, 0.15 * s + 0.013 * c), (0.21 * c - 0.016 * s, 0.21 * s + 0.016 * c),
                (0.21 * c + 0.016 * s, 0.21 * s - 0.016 * c), (0.15 * c + 0.013 * s, 0.15 * s - 0.013 * c)], 0.01, 0.1)
        with f.frame(move(0, 0, 0.115), turn("z", 100 - p["needle"])):
            f.plate("lake", [(-0.05, -0.022), (0.19, 0.0), (-0.05, 0.022)], 0.012)
        f.lathe("brass", [(0.035, 0.1), (0.035, 0.14), (0.005, 0.14)], 10)
    return m @ move(0, 0, 0.5)


def comma(r0, r1, a0, a1, fat, n=22):
    """A streak of gas: it runs in from the edge on a spiral, thick in the middle and thin at both ends."""
    t = np.linspace(0, 1, n)
    a = np.radians(a0 + (a1 - a0) * t)
    r = r0 + (r1 - r0) * t**0.8
    w = fat * np.sin(np.pi * np.clip(t * 0.96 + 0.02, 0, 1)) ** 0.7 / 2
    out, into = r + w, np.maximum(r - w, 0.01)
    return [*zip(out * np.cos(a), out * np.sin(a)), *zip((into * np.cos(a))[::-1], (into * np.sin(a))[::-1])]


PANE = 0.7


def window(f, p):
    """The face, on a sheet whose z looks out: gas that turns, two eyes in it that are eddies, and a mouth."""
    gas, (wide, brow) = min(max(p["gas"], 0.0), 1.0), p["eyes"]
    a = np.linspace(0, TAU, 37)[:-1]
    f.plate("deep", np.stack([np.cos(a), np.sin(a)], 1) * (PANE + 0.02), 0.01, 0.0)
    with f.frame(scale(max(gas, NONE))), f.spinning("z", -360 * p["whirl"]):
        for i in range(3):
            with f.frame(turn("z", 120 * i)):
                f.plate("fume", comma(0.56, 0.16, 0, 215, 0.25), 0.008, 0.012)
                f.plate("fume2", comma(0.6, 0.3, 40, 190, 0.1), 0.008, 0.024)
                f.plate("fume2", comma(0.36, 0.12, 120, 300, 0.07), 0.008, 0.024)
    for s in (-1, 1):
        with f.frame(move(s * 0.265, 0.1, 0.03), shown(gas > 0.15)):
            size = 0.55 + 0.45 * gas
            with f.frame(scale(size, size * max(wide, 0.05), 1)):
                a = np.linspace(0, TAU, 25)[:-1]
                f.plate("deep", np.stack([0.235 * np.cos(a), 0.255 * np.sin(a)], 1), 0.008, 0.0)
                f.plate("eye", np.stack([0.2 * np.cos(a), 0.22 * np.sin(a)], 1), 0.008, 0.012)
                with f.spinning("z", -360 * 2 * p["whirl"] * s):
                    f.plate("deep", comma(0.13, 0.02, 0, 400, 0.055, 30), 0.008, 0.024)
            # The brow: a dark streak that cuts the eye off above
            with f.frame(move(0, 0.2 * size * wide, 0.03), turn("z", s * brow)):
                f.plate("deep", [(-0.27, -0.03), (0.25, -0.05), (0.27, 0.06), (0.05, 0.13), (-0.25, 0.09)], 0.008)
    with f.frame(move(0, -0.33, 0.04), shown(gas > 0.15)):
        t = np.linspace(-1, 1, 15)
        wave = 0.022 * np.sin(t * 5.5 + 0.6)
        high = (0.035 + 0.17 * p["mouth"]) * np.sqrt(np.maximum(1 - t * t, 0))
        f.plate("deep", [*zip(0.27 * t, wave - 0.05 * t * t + high), *zip(0.27 * t[::-1], (wave - 0.05 * t * t - high - 0.004)[::-1])], 0.008)
    # Light on the glass
    for r, a0, a1, w in ((0.57, 112, 158, 0.07), (0.57, 166, 178, 0.06), (0.56, -52, -28, 0.045)):
        a = np.radians(np.linspace(a0, a1, 12))
        q = w * np.sin(np.linspace(0.25, math.pi - 0.25, 12)) / 2
        f.plate("shine", [*zip((r + q) * np.cos(a), (r + q) * np.sin(a)), *zip(((r - q) * np.cos(a))[::-1], ((r - q) * np.sin(a))[::-1])], 0.006,
                0.075)


DOME = [(0.74, -0.72), (0.9, -0.62), (1.03, -0.3), (1.06, 0.05), (0.98, 0.4), (0.8, 0.7), (0.52, 0.92), (0.24, 1.02), (0.05, 1.04)]


def helmet(f, p, m, crest=None):
    """A cupola of lead in gores, with the window in a neck of its own. The frame has x forward and z up; `crest` draws something more in it."""
    pan, nod, roll = p["face"]
    h = at(m, *p["head"])
    a = math.radians(pan)
    face = np.eye(4)
    face[:3, 0], face[:3, 1] = (-math.cos(a), -math.sin(a), 0), (math.sin(a), -math.cos(a), 0)
    face[:3, 3] = h
    face = face @ turn("y", -nod) @ turn("x", roll)
    with f.frame(face):
        f.lathe("lead", DOME, 48, crease=80)
        path = curve([(r + 0.012, z) for r, z in DOME[1:-1]], 26)
        for i in range(9):
            b = i / 9 * TAU + math.pi  # none of them runs behind the window
            f.tube("solder", [(r * math.cos(b), r * math.sin(b), z) for r, z in path], 0.042 * (1 + 0.2 * np.sin(np.arange(26) * 1.3 + i)), 8)
        f.lathe("solder", [(0.92, -0.62), (0.98, -0.58), (0.96, -0.5), (0.9, -0.5)], 40)
        # On top the relief valve
        f.lathe("lead2", [(0.3, 0.98), (0.3, 1.06), (0.2, 1.1), (0.14, 1.12)], 24)
        f.lathe("brass", [(0.13, 1.06), (0.13, 1.24), (0.2, 1.27), (0.2, 1.33), (0.08, 1.4), (0.02, 1.4)], 20)
        # The window; x to the right as seen, y up, z out
        look = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)
        with f.frame(move(0.0, 0, -0.02) @ look):
            f.lathe("lead2", [(PANE + 0.2, 0.45), (PANE + 0.2, 0.96), (PANE + 0.24, 1.0), (PANE + 0.24, 1.15), (PANE + 0.19, 1.2), (PANE + 0.03, 1.2),
                              (PANE, 1.16), (PANE, 1.02)], 44)
            for i in range(8):
                b = (i + 0.5) / 8 * TAU
                with f.frame(move((PANE + 0.12) * math.cos(b), (PANE + 0.12) * math.sin(b), 1.19)):
                    f.lathe("brass", [(0.075, 0), (0.075, 0.05), (0.04, 0.09), (0.01, 0.09)], 10)
            with f.frame(move(0, 0, 1.085)):  # clear of the dome behind it
                window(f, p)
        # Where the hose goes in, high at the back
        back = aim((-0.72, -0.1, 0.62), (-1, -0.1, 0.55))
        with f.frame(back):
            f.lathe("lead2", [(0.3, -0.1), (0.34, 0.12), (0.27, 0.2), (0.2, 0.22), (0.2, 0.34)], 22)
            f.lathe("brass", [(0.17, 0.3), (0.25, 0.3), (0.25, 0.48), (0.17, 0.48)], 20)
        if crest:
            crest(f)
    b = face @ back
    return at(b, 0, 0, 0.4), b[:3, 2]


def glove(f, m, closed, s):
    """A rubber gauntlet. Its frame: the bar that it holds runs along y through the origin, the wrist is on the side of x, and `s` says on which side
    of the hand the thumb is."""
    with f.frame(m):
        f.ball("rubber", (0.2, 0, 0.17), (0.25, 0.3, 0.17), 18)
        for i in range(4):
            y = (i - 1.5) * 0.145
            long = (0.17, 0.19, 0.18, 0.15)[i]
            a, q = math.radians(180 - 8), v(0.06, y, 0.24 - 0.02 * abs(i - 1.4))
            pts = [q]
            for k in range(3):
                q = q + v(math.cos(a), 0, math.sin(a)) * long
                pts.append(q)
                a += math.radians(8 + 70 * closed)
            f.tube("rubber", curve(pts, 12), [0.085, 0.09, 0.085, 0.07], 10)
        a = np.radians(np.linspace(0, 130 * closed + 12, 4))
        q = [v(0.2, s * 0.26, 0.1)]
        for w in a[1:]:
            q.append(q[-1] + v(-math.cos(w) * 0.6, s * 0.2 * (1 - closed), -math.sin(w)) * 0.17)
        f.tube("rubber", curve(q, 10), [0.095, 0.095, 0.075], 10)


def arm(f, p, m, skin, s, hand, closed, cap=None):
    """From the shoulder into the glove. `hand` is the frame of the glove; the wrist comes out of it. `cap` draws something more on the shoulder."""
    wrist = at(hand, 0.42, 0, 0.13)
    out = -m[:3, 1] if s < 0 else m[:3, 1]
    root = skin.at(0.74, 90.0 if s < 0 else 270.0) - out * 0.22
    give = out * 0.9 - v(0, 0, 1.0) - m[:3, 0] * 0.35
    elbow, end = bent(root, wrist, 1.24, 1.12, give)
    air = 0.35 + 0.65 * p["air"]
    way = [root, root + (elbow - root) * 0.5 + out * 0.1, elbow, elbow + (end - elbow) * 0.55, end]
    limb = sleeve(way, [0.5, 0.53, 0.47, 0.43, 0.34], np.cross(elbow - root, end - elbow) + 1e-6, air, square=2.2, buckle=0.5 * (1 - p["air"]),
                  seed=3.0 + s)
    limb.draw(f, "lead", 37, 30)
    for u, r in ((0.16, 0.05), (0.44, 0.045), (0.6, 0.045)):
        seam(f, limb, (u, u), (0, 360), r, 40, lumps=9)
    seam(f, limb, (0.16, 0.95), (100, 100), 0.04, 30)
    if cap:
        cap(f, limb, s)
    # The cuff of the glove
    d = unit(end - elbow)
    with f.frame(aim(end - d * 0.22, d)):
        f.lathe("rubber", [(0.3, -0.16), (0.44, -0.14), (0.42, -0.04), (0.3, 0.2), (0.24, 0.36)], 24)
        f.lathe("brass", [(0.36, 0.0), (0.42, 0.0), (0.4, 0.08), (0.34, 0.08)], 24)
    glove(f, hand, closed, s)


def leg(f, p, m, skin, s, foot, toe, crust=None):
    """From the hips into a boot of lead. The boot stands on the floor, whatever the suit does."""
    pan = 180 + p["pan"] - s * 8
    x, y = foot
    boot = move(x, y, 0) @ turn("z", pan) @ move(0.55, 0, 0) @ turn("y", toe) @ move(-0.55, 0, 0)  # it rolls over the toe
    ankle = at(boot, -0.12, 0, 0.72)
    out = -m[:3, 1] if s < 0 else m[:3, 1]
    hip = at(m, 0, (-0.52 if s < 0 else 0.52), -0.2)
    knee, _ = bent(hip, ankle, 0.62, 0.62, m[:3, 0] + out * 0.5)
    limb = sleeve([hip, knee, ankle + (0, 0, 0.06), ankle - (0, 0, 0.2)], [0.58, 0.56, 0.5, 0.42], out, 0.4 + 0.6 * p["air"], square=2.3,
                  buckle=0.5 * (1 - p["air"]), seed=6.0 + s)
    limb.draw(f, "lead", 28, 30)
    seam(f, limb, (0.38, 0.38), (0, 360), 0.045, 40, lumps=9)
    with f.frame(boot):
        # A sole as thick as a brick, an upper in one piece, and straps
        side = [(-0.62, -0.3), (-0.54, -0.42), (0.3, -0.47), (0.72, -0.4), (0.9, -0.18), (0.9, 0.18), (0.72, 0.4), (0.3, 0.47), (-0.54, 0.42),
                (-0.62, 0.3)]
        f.plate("dark", side, 0.24, 0.12)
        f.plate("solder", [(q * 1.03, w * 1.04) for q, w in side], 0.05, 0.255)
        up = Skin(spline([(0.0, 0, 0.26), (0.0, 0, 0.48), (-0.1, 0, 0.7), (-0.14, 0, 0.92), (-0.14, 0, 1.02)], 5),
                  spline([(0.8, 0, 0), (0.78, 0, 0), (0.52, 0, 0), (0.46, 0, 0), (0.5, 0, 0)], 5),
                  spline([(0, 0.42, 0), (0, 0.44, 0), (0, 0.42, 0), (0, 0.44, 0), (0, 0.48, 0)], 5), 2.4, 0.0, 8.0)
        up.draw(f, "lead2", 21, 34)
        f.tube("solder", up.at(np.full(41, 1.0), np.linspace(0, 360, 41)), 0.055, 8, caps=False)
        for u in (0.36, 0.66):
            up.draw(f, "strap", 3, 34, (u - 0.055, u + 0.055), out=0.025)
            with f.frame(up.frame(u, -s * 62.0)):
                f.block("brass", (0.18, 0.17, 0.05), (0, 0, 0.04), 0.02)
        f.ball("brass", (0.66, 0, 0.36), (0.23, 0.3, 0.13), 18)
        if crust:
            crust(f, up, s)


# ---------------------------------------------------------------------------------------------------------------------
# The hose
# ---------------------------------------------------------------------------------------------------------------------
HORN = 1.35  # how long the horn is, and where on it the hand is
HOLD = 0.34


def horn(f):
    """A trumpet of lead at the end of the hose. It runs along z from where the hose goes in."""
    f.lathe("brass", [(0.13, -0.1), (0.21, -0.08), (0.21, 0.08), (0.14, 0.1)], 20)
    f.lathe("lead2", [(0.13, 0.05), (0.13, 0.7), (0.17, 0.88), (0.27, 1.06), (0.42, 1.2)], 28)
    f.lathe("solder", [(0.38, 1.15), (0.46, 1.17), (0.46, 1.23), (0.4, 1.25), (0.36, 1.2)], 28)
    f.lathe("brass", [(0.14, 0.64), (0.21, 0.66), (0.21, 0.76), (0.15, 0.78)], 20)
    f.lathe("fumedark", [(0.4, 1.2), (0.16, 0.95), (0.02, 0.95)], 24)


def hose(f, p, start, out, end, into):
    """Ribbed red rubber. A bulge can run along it."""
    way = [start, start + out * 0.4, *(v(*q) for q in p["hose"]), end - into * 0.45, end]
    path = spline(way, 14)
    path = curve(path, 181)
    s = np.linspace(0, 1, 181)
    where, big = p["pulse"]
    r = 0.15 * (1 + 0.1 * np.cos(np.arange(181) * TAU / 3)) * (1 + big * np.exp(-(((s - where) / 0.045) ** 2)))
    path[:, 2] = np.maximum(path[:, 2], r + 0.01)
    f.tube("rubber", path, r, 12)


# ---------------------------------------------------------------------------------------------------------------------
# All of it
# ---------------------------------------------------------------------------------------------------------------------
PUFFS = 10  # clouds that there may be at a time


def pointing(p):
    """The way of the horn."""
    a, near = (math.radians(q) for q in p["aim"])
    return v(math.cos(a) * math.cos(near), -math.sin(near), math.sin(a) * math.cos(near))


def diver(GROWN=None, CREST=None, CRUST=None, CAP=None, **pose):
    """GROWN is what sits on the trunk, CREST what sits on the helmet, CRUST on a boot and CAP on a shoulder."""
    p = {**REST, **pose}
    f = Wash()
    f.live = p["live"] > 0
    m, skin = body(p)
    trunk(f, p, m, skin)
    if GROWN:
        GROWN(f, p, m, skin)
    wheel = valve(f, p, skin)
    start, out = helmet(f, p, m, CREST)
    # The far hand holds the horn, thumb up; the near one the rim of the wheel, or whatever `near` says
    d, far = pointing(p), v(*p["far"])
    side = unit(np.cross(d, (0, 0, 1)))
    grip = np.eye(4)
    grip[:3, 1], grip[:3, 0] = d, unit(v(0.75, 0.35, 0.45) - d * d.dot(v(0.75, 0.35, 0.45)))
    grip[:3, 2], grip[:3, 3] = np.cross(grip[:3, 0], grip[:3, 1]), far
    arm(f, p, m, skin, 1, grip, p["grip"][1], CAP)
    with f.frame(aim(far - d * HOLD, d, up=side)):
        horn(f)
    a, on = math.radians(p["rim"][0]), p["rim"][1]
    rim = at(wheel, GRIPS * math.cos(a), GRIPS * math.sin(a), 0.0)
    z = unit(wheel[:3, 2] * on + unit(v(*p["back"][0])) * (1 - on))
    x = (wheel[:3, 0] * math.cos(a) * 1.0 + wheel[:3, 1] * (math.sin(a) - 0.25)) * on + unit(v(*p["back"][1])) * (1 - on)
    x = unit(x - z * z.dot(x))
    hold = np.eye(4)
    hold[:3, 0], hold[:3, 1], hold[:3, 2], hold[:3, 3] = x, np.cross(z, x), z, rim * on + v(*p["near"]) * (1 - on)
    arm(f, p, m, skin, -1, hold, p["grip"][0], CAP)
    for s, foot, toe in zip((-1, 1), p["feet"], p["toes"]):
        leg(f, p, m, skin, s, foot, toe, CRUST)
    hose(f, p, start, out, far - d * HOLD, d)
    now = {n: q for n, *q in p["steam"]}
    for n in range(PUFFS):
        x, y, z, right, up, lean, age, size = now.get(n, (0, 0, 1, 0, 0, 0, 0.5, 0.0))
        far_ = 1 - (1 - age) ** 1.7
        # In the end it thins out; drawn out to its full length it would look like a blade of grass
        wisp(f, SHEET, drift(SHEET, (x, y, z), right * far_, up * far_), size * min((1 - age) / 0.34, 1.0), age, seed=n, lean=lean)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def breath(t):
    """What leaks out of him all day, a little from the collar and a little out of the horn. It is heavy and sinks. At `t` 0 and 1 it is the same."""
    return ((0, 1.35, -0.3, 3.95, 0.42, -0.9, -60, (t + 0.45) % 1.0, 0.34), (1, -2.98, 0.2, 2.35, 0.1, -1.35, -80, (t + 0.05) % 1.0, 0.36))


def idle(i):
    """The gas turns behind the glass, the needle trembles, and he breathes, though there is nobody to breathe."""
    w = i / 24 * TAU
    s, late = math.sin(w), math.sin(w - 0.8)
    x, y, z = REST["far"]
    return dict(
        trunk=tuple((a, b + 0.022 * s * k / 6, c * (1 + 0.012 * s), d * (1 + 0.016 * s)) for k, (a, b, c, d) in enumerate(REST["trunk"])),
        head=(REST["head"][0], 0.0, REST["head"][2] + 0.03 * late), face=(REST["face"][0], REST["face"][1] + 0.7 * late, 0.0),
        far=(x, y, z + 0.035 * late), aim=(REST["aim"][0] + 1.4 * late, REST["aim"][1]), whirl=i / 24 / 3,
        needle=5 * math.sin(5 * w) + 4 * math.sin(7 * w), eyes=({16: 0.5, 17: 0.08, 18: 0.6}.get(i, 1.0), REST["eyes"][1]), steam=breath(i / 24),
    )


START = {**REST, **idle(0)}


def act(i, last, poses, **fixed):
    """Frame `i` on the way through `poses`, lit as it then stands."""
    p = {**START, **play(i, START, poses, **fixed)}
    return {**p, "live": 1.0 if i else 0.0, "steam": (*breath(i / last), *(q for q in p["steam"] if q[0] > 1 and 0 < q[7] < 1))}


def hit(i):
    """The blow opens a seam in his belly. The hand lets the wheel go and pats the lead shut, twice."""
    x, y, z = START["hips"]
    leak = v(-0.72, -1.36, 1.95)  # where the gas gets out
    on, off = tuple(leak + v(-0.02, -0.16, 0.0)), tuple(leak + v(-0.3, -0.62, 0.25))
    blow = dict(hips=(x + 0.4, y, z - 0.1), lean=-12.0, face=(66.0, 8.0, 10.0), head=(0.02, 0.0, 2.9), far=(-1.75, 0.3, 3.1), aim=(160.0, 4.0),
                rim=(-8.0, 0.75), grip=(0.4, 1.0), needle=95.0, eyes=(1.25, -22.0), mouth=0.95)
    look = dict(hips=(x + 0.2, y, z - 0.12), lean=2.0, face=(60.0, -20.0, 6.0), head=(0.2, 0.0, 2.92), far=(-1.9, 0.25, 2.75), aim=(176.0, 4.0),
                rim=(-8.0, 0.0), near=off, grip=(0.0, 1.0), needle=60.0, eyes=(1.2, -16.0), mouth=0.8)
    pat = {**look, "hips": (x + 0.12, y, z - 0.16), "lean": 9.0, "near": on, "needle": 20.0, "eyes": (0.8, 6.0), "mouth": 0.35}
    again = {**pat, "near": tuple(leak + v(-0.2, -0.45, 0.16)), "lean": 7.0}
    t = lambda a, long: (i - a) / long
    jets = [(n, *leak, right, up, lean, t(a, long), size) for n, a, long, right, up, lean, size in
            ((2, 0.3, 4.5, -1.15, 0.45, 150, 0.62), (3, 0.9, 5.0, -0.9, 0.95, 130, 0.5), (4, 1.6, 4.6, -1.2, 0.1, 175, 0.42),
             (5, 3.4, 3.4, -0.6, 0.6, 130, 0.26))]
    return act(i, 7, [(0, {}), (1, blow), (2, look), (3, pat), (4, again), (5, pat), (7, {})],
               whirl=START["whirl"] + 2 * i / 7 / 3 if i < 7 else START["whirl"], steam=jets)


def strike(i):
    """Two pulls at the wheel; a bulge runs through the hose while he leans back; then he leans in, and out of the horn comes the cloud."""
    x, y, z = START["hips"]
    near, far = START["feet"]
    t = START["trunk"]
    draw = dict(hips=(x + 0.22, y, z - 0.08), lean=0.0, far=(-1.45, -0.2, 2.35), aim=(196.0, 10.0), face=(52.0, -10.0, 4.0), eyes=(0.75, 24.0),
                mouth=0.1, needle=45.0)
    full = dict(hips=(x + 0.42, y, z - 0.14), lean=-8.0, far=(-1.1, -0.45, 2.3), aim=(188.0, 12.0), face=(48.0, 4.0, 6.0), head=(0.06, 0, 3.0),
                eyes=(0.62, 28.0), mouth=0.05, needle=100.0,
                trunk=tuple((a, b, c * 1.07, d * 1.09) for a, b, c, d in t), feet=(near, (far[0] - 0.1, far[1])), toes=(0.0, 12.0))
    lean_in = dict(hips=(x - 0.8, y, z - 0.2), lean=22.0, far=(-3.06, -0.35, 2.8), aim=(182.0, 4.0), face=(46.0, 1.0, -4.0), head=(0.34, 0, 2.94),
                   eyes=(1.2, 26.0), mouth=1.0, needle=112.0,
                   trunk=tuple((a, b, c * 0.97, d * 0.95) for a, b, c, d in t), feet=((near[0] - 0.3, near[1]), (far[0] - 0.85, far[1])),
                   toes=(18.0, 0.0))
    hold = {**lean_in, "hips": (x - 0.86, y, z - 0.23), "lean": 23.0, "far": (-2.98, -0.35, 2.86), "aim": (178.0, 4.0), "needle": 60.0}
    back = dict(hips=(x - 0.3, y, z - 0.08), lean=11.0, far=(-2.25, 0.1, 2.6), aim=(184.0, 5.0),
                feet=((near[0] - 0.12, near[1]), (far[0] - 0.3, far[1])), toes=(6.0, 14.0), eyes=(0.9, 18.0), mouth=0.4, needle=10.0)
    rim = through([(0, START["rim"][0]), (1, 48.0), (3, -46.0), (4, 40.0), (6, -56.0), (9, -50.0), (13, START["rim"][0])], i)
    wheel = through([(0, 0.0), (1, 0.0), (3, -94.0), (4, -100.0), (6, -200.0), (8, -320.0), (10, -360.0), (13, -360.0)], i)
    age = lambda a, long: (i - a) / long
    cloud = [(n, a, b, c, right, up, lean, age(at_, long), size) for n, a, b, c, right, up, lean, at_, long, size in (
        (2, -3.68, 0.75, 2.74, 0.66, 0.05, 175, 5.7, 6.5, 1.16), (3, -3.6, 0.9, 2.95, 0.55, 1.05, 110, 5.8, 6.8, 1.2),
        (4, -3.6, 0.8, 2.45, 0.55, -1.0, 200, 5.8, 6.4, 1.14), (5, -3.25, 0.9, 2.7, 0.9, 0.45, 80, 6.2, 6.4, 1.0),
        (6, -3.45, 0.7, 3.1, 0.8, 1.8, 90, 6.4, 6.4, 0.95), (7, -3.72, 0.6, 2.72, 0.6, -0.1, 160, 5.6, 5.8, 0.95))]
    return act(i, 13, [(0, {}), (3, draw), (5, full), (7, lean_in), (9, hold), (11, back), (13, {})], rim=(rim, 1.0), valve=wheel, steam=cloud,
               pulse=(float(np.interp(i, (0, 6.4), (0.02, 1.02))),
                      1.0 if 0 < i < 7 else 0.0), whirl=START["whirl"] + 4 * i / 13 / 3 if i < 13 else START["whirl"])


def fall(i):
    """The gas leaves him by every seam. He sits down behind his boots and folds up like a lantern, and the head comes to rest on it, empty."""
    x, y, z = START["hips"]
    t = START["trunk"]
    burst = dict(hips=(x + 0.1, y, z + 0.02), lean=-6.0, face=(64.0, 12.0, 8.0), far=(-1.9, 0.2, 3.2), aim=(158.0, 4.0), rim=(-8.0, 0.0),
                 near=(0.75, -2.1, 3.3), grip=(0.0, 0.7), eyes=(1.3, -26.0), mouth=1.0, needle=125.0,
                 trunk=tuple((a, b, c * 1.06, d * 1.08) for a, b, c, d in t))
    sag = dict(hips=(x + 0.2, y + 0.1, z - 0.35), lean=8.0, face=(60.0, -16.0, -10.0), head=(0.3, 0.0, 2.5), far=(-1.85, 0.0, 1.9), aim=(205.0, 4.0),
               rim=(-8.0, 0.0), near=(0.9, -2.0, 2.0), grip=(0.2, 1.0), eyes=(0.75, -20.0), mouth=0.5, needle=-40.0,
               air=0.62, gas=0.75, back=((0.2, -0.9, 0.3), (0.3, 0.3, 0.9)),
               trunk=((0.0, -0.45, 0.9, 0.78), (0.02, -0.02, 1.25, 1.0), (0.12, 0.5, 1.42, 1.12), (0.14, 1.05, 1.42, 1.08), (0.12, 1.52, 1.3, 0.98),
                      (0.12, 1.8, 1.02, 0.86), (0.14, 1.95, 0.78, 0.74)))
    sit = dict(hips=(x + 0.32, y + 0.45, 0.62), lean=4.0, face=(58.0, -20.0, 14.0), head=(0.28, -0.1, 1.72), far=(-1.9, -0.6, 0.42), aim=(186.0, 6.0),
               rim=(-8.0, 0.0), near=(1.6, -1.7, 0.42), grip=(0.1, 1.0), eyes=(0.42, -20.0), mouth=0.2, needle=-70.0,
               air=0.28, gas=0.42, back=((0.1, -0.2, 1.0), (-0.75, 0.5, 0.3)),
               trunk=((0.0, -0.3, 1.0, 0.86), (0.02, -0.05, 1.32, 1.06), (0.1, 0.28, 1.46, 1.16), (0.14, 0.6, 1.42, 1.12), (0.16, 0.86, 1.28, 1.0),
                      (0.16, 1.03, 1.02, 0.86), (0.18, 1.12, 0.78, 0.74)))
    heap = {**sit, "hips": (x + 0.3, y + 0.5, 0.42), "face": (62.0, -13.0, 24.0), "head": (0.22, -0.25, 1.42), "far": (-1.95, -0.7, 0.3),
            "aim": (181.0, 6.0), "near": (1.68, -1.75, 0.26), "eyes": (0.15, -20.0), "mouth": 0.05, "needle": -90.0, "air": 0.0, "gas": 0.0,
            "trunk": ((0.0, -0.26, 1.05, 0.9), (0.02, -0.1, 1.38, 1.12), (0.08, 0.1, 1.5, 1.2), (0.12, 0.32, 1.44, 1.14), (0.14, 0.5, 1.28, 1.0),
                      (0.14, 0.64, 1.02, 0.86), (0.16, 0.72, 0.78, 0.74))}
    bob = {**heap, "head": (0.22, -0.2, 1.56), "face": (60.0, -18.0, 17.0)}
    age = lambda a, long: (i - a) / long
    out = [(n, a, b, c, right, up, lean, age(at_, long), size) for n, a, b, c, right, up, lean, at_, long, size in (
        (2, -0.8, -1.3, 2.0, -1.2, 0.5, 150, 0.4, 7.0, 0.75), (3, 1.3, -1.4, 3.3, 0.55, 0.9, 40, 0.8, 7.5, 0.72), (4, -0.7, -1.0, 3.9, -1.0, 0.9, 130,
            1.6, 7.5, 0.7),
        (5, 0.9, -1.8, 1.9, 0.9, 0.5, 20, 2.6, 7.0, 0.66), (6, -0.6, -1.6, 1.5, -1.1, 0.7, 140, 4.4, 7.0, 0.6), (7, 0.5, -1.5, 2.2, 0.6, 1.4, 60, 5.6,
            7.6, 0.62), (8, -0.2, -1.5, 1.8, -0.5, 1.7, 100, 8.2, 7.6, 0.55))]
    hose = ((1.65, 1.0, 1.9), (2.1, 0.5, 0.7), (1.95, -0.7, 0.17), (1.1, -1.9, 0.16), (-0.6, -2.1, 0.16), (-1.5, -1.7, 0.16), (-1.3, -1.0, 0.2))
    p = act(i, 15, [(0, {}), (1, burst), (4, sag), (8, sit), (11, heap), (12, bob), (13, heap), (15, heap)], steam=out,
            whirl=START["whirl"] + 3 * i / 15 / 3,
            hose=through([(0, START["hose"]), (2, START["hose"]), (9, hose), (15, hose)], i))
    if i:  # what leaks out of a whole suit is no more
        p["steam"] = tuple(q for q in p["steam"] if q[0] > 1 or i < 5)
    return p


STUFFS = {
    "lead": stuff((158, 164, 188), (34, 36, 58), 1.0, 0.42),
    "lead2": stuff((186, 192, 210), (40, 44, 66), 1.0, 0.38),
    "solder": stuff((226, 230, 236), (58, 62, 84), 0.9, 0.2, 0.75),
    "lead3": stuff((138, 146, 176), (30, 34, 56), 1.0, 0.45),
    "dark": stuff((110, 114, 140), (24, 24, 42), 1.0, 0.5),
    "strap": stuff((150, 96, 60), (60, 30, 18), 1.0, 0.4),
    "rubber": stuff((190, 72, 58), (72, 16, 18), 1.0, 0.4, 0.85),
    "wheel": stuff((250, 200, 78), (100, 58, 8), 1.0, 0.3),
    "deep": stuff((26, 62, 44), (10, 30, 22), 1.0, 0.0, 0.6),
    "fumedark": stuff((46, 84, 52), (14, 36, 24), 1.0, 0.3, 0.7),
    "fume": stuff((104, 178, 74), (30, 84, 36), 1.0, 0.0, 0.4, True),
    "fume2": stuff((172, 222, 92), (60, 116, 40), 1.0, 0.0, 0.3, True),
    "eye": stuff((244, 255, 168), (96, 130, 30), 1.0, 0.0, 0.5, True),
    "shine": stuff((250, 255, 246), (150, 180, 160), 0.7, 0.0, 0.2),
    # Drawn steam, in the color of the gas
    "vapour": stuff((190, 226, 104), (44, 74, 30), 0.9, 0.0, 0.0),
    "vapour2": stuff((132, 184, 78), (44, 74, 30), 1.0, 0.0, 0.0),
    "stroke": stuff((36, 62, 34), (22, 44, 24), 1.0, 0.0, 0.0),
}

FOES = {"diver": dict(make=diver, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(100, 12, 18), stuffs=STUFFS, hand=["--glow", 0],
                      **VIEW)}


# ---------------------------------------------------------------------------------------------------------------------
# The Lime Diver of the gas purifiers. There the gas has to pass through trays of slaked lime. He is of cast iron in green paint, the gas in him has
# come out white, and the lime lies on him like snow and has set on his boots
# ---------------------------------------------------------------------------------------------------------------------
def runs(a, seed=0.0):
    """How far a coat of lime has run down at the angle `a`, 0..1: a wavy edge with a few long drops."""
    return 0.32 + 0.16 * np.sin(2 * a + seed) + 0.1 * np.sin(5 * a + 2.3 * seed) + 0.5 * np.maximum(np.sin(4 * a + 1.7 * seed + 0.6), 0) ** 7


def coat(f, skin, lo, hi, seed, out=0.035, rows=9, cols=72, mat="lime"):
    """Lime on a shell from the place `lo` toward `hi`, as far as it has run."""
    a = np.linspace(0, 360, cols + 1)
    u = lo + (hi - lo) * np.linspace(0, 1, rows)[:, None] * runs(np.radians(a), seed)[None, :]
    lift = out * np.array([1.0] * (rows - 2) + [0.8, -0.2])[:, None]
    pts = skin.at(u, a[None, :], lift)
    grid(f, mat, pts, np.linspace(0, 1, rows)[:, None], np.radians(a)[None, :], 1.0)


def snowed(f, p, m, skin):
    """On the shoulders, up to the collar."""
    coat(f, skin, 0.955, 0.45, 1.0, 0.045)


def dusted(f, limb, s):
    """And on the upper arms."""
    coat(f, limb, 0.0, 0.62, 2.0 + s, 0.05)


def powdered(f):
    """On top of the helmet, round the valve."""
    path = curve([(r + 0.05, z + 0.02) for r, z in DOME[1:-1]][::-1], 40)
    a = np.linspace(0, TAU, 73)
    s = np.linspace(0.0, 1, 10)[:, None] * (0.95 * runs(a, 3.4))[None, :]
    r, z = (np.interp(s, np.linspace(0, 1, 40), path[:, k]) for k in (0, 1))
    r = r - 0.05 * (np.arange(10) == 9)[:, None]
    grid(f, "lime", np.stack([r * np.cos(a), r * np.sin(a), z], -1), s, a[None, :], 1.0)
    f.ball("lime", (0.02, 0.0, 1.42), (0.17, 0.16, 0.09), 14)


def limed(f, up, s):
    """Set on the boot like mortar: a coat from the sole up, and lumps."""
    coat(f, up, -0.02, 1.5, 0.7 + s, 0.05)
    rng = np.random.default_rng(6 + s)
    for i in range(11):
        a = i / 11 * TAU + 0.2
        x, y = (0.85 if math.cos(a) > 0 else 0.6) * math.cos(a), 0.46 * math.sin(a)
        f.ball("lime" if i % 3 else "lime2", (x, y, 0.13 + 0.1 * rng.random()), (0.17 + 0.07 * rng.random(), 0.13, 0.11 + 0.05 * rng.random()), 10)


MOVES = dict(idle=idle, hit=hit, strike=strike, fall=fall)
FOES["diver_lime"] = dict(
    make=functools.partial(diver, GROWN=snowed, CREST=powdered, CRUST=limed, CAP=dusted), clips=MOVES, room=(100, 12, 18), hand=["--glow", 0], **VIEW,
    stuffs={
        **STUFFS,
        "lead": stuff((92, 164, 154), (12, 50, 56), 1.0, 0.42),
        "lead2": stuff((66, 134, 130), (10, 42, 48), 1.0, 0.42),
        "lead3": stuff((78, 148, 140), (10, 44, 50), 1.0, 0.5),
        "solder": stuff((206, 226, 206), (40, 72, 68), 1.0, 0.2, 0.75),
        "rubber": stuff((226, 160, 84), (86, 44, 14), 1.0, 0.4, 0.85),
        "dark": stuff((86, 82, 104), (20, 16, 28), 1.0, 0.5),
        "strap": stuff((96, 70, 72), (34, 20, 26), 1.0, 0.4),
        "wheel": stuff((250, 226, 140), (110, 70, 16), 1.0, 0.25),
        "lime": stuff((255, 252, 240), (86, 84, 100), 0.6, 0.25),
        "lime2": stuff((226, 226, 226), (76, 76, 96), 0.9, 0.3),
        "deep": stuff((66, 70, 100), (18, 18, 36), 1.0, 0.0, 0.8, True),
        "fume": stuff((206, 212, 224), (60, 62, 84), 0.9, 0.0, 0.4, True),
        "fume2": stuff((250, 250, 246), (86, 86, 104), 0.5, 0.0, 0.3, True),
        "eye": stuff((255, 244, 170), (120, 84, 20), 0.8, 0.0, 0.6, True),
        "fumedark": stuff((120, 124, 146), (30, 30, 50), 1.0, 0.0, 0.5, True),
        "vapour": stuff((255, 253, 246), (84, 80, 98), 0.4, 0.0, 0.0),
        "vapour2": stuff((208, 206, 220), (60, 56, 76), 0.8, 0.0, 0.0),
        "stroke": stuff((70, 66, 88), (40, 36, 54), 1.0, 0.0, 0.0),
    },
)


# ---------------------------------------------------------------------------------------------------------------------
# The Bluestone Diver. In the tanks copper and acid make blue vitriol, and it grows in crystals on whatever hangs in the liquor. He has hung in it too
# long: his suit is copper, and the crystals stand on his shoulders, on the helmet and on his boots
# ---------------------------------------------------------------------------------------------------------------------
def crystal(f, at_, way, long, wide, spin=0.0):
    """A slanting column with flat sides. Its foot is sunk into what it grows on."""
    with f.frame(aim(at_, way), turn("z", spin), scale(wide, wide * 0.72, long)):
        k = np.arange(6)
        a = k / 6 * TAU
        c, s = np.cos(a), np.sin(a)
        # The end is cut off askew, and one narrow face runs round it
        ring = lambda r, z, lean: np.stack([r * c, r * s, z + lean * r * c], 1)
        pts = np.vstack([ring(0.86, -0.15, 0.0), ring(1.0, 0.72, 0.1), ring(0.62, 0.93, 0.16), [[0.1, 0.0, 1.0]]])
        for i in range(6):
            j = (i + 1) % 6
            mat = ("blue", "blue2", "blue3")[i % 3]
            q = pts[[i, j, 6 + i, 6 + j]]
            f.add(mat, q, [(0, 1, 2), (1, 3, 2)], False)
            f.add("blueedge" if i % 2 else "blue", pts[[6 + i, 6 + j, 12 + i, 12 + j, 18]], [(0, 1, 2), (1, 3, 2), (2, 3, 4)], False)


# On the trunk: where along and around it, how long, how wide, and how far it leans out. The near shoulder is at 90, the back at 180
CLUSTER = (
    (0.9, 114, 1.55, 0.33, 0.66), (0.86, 92, 1.1, 0.27, 1.0), (0.93, 138, 1.2, 0.29, 0.5), (0.84, 132, 0.86, 0.2, 1.1), (0.94, 84, 0.8, 0.2, 0.5),
    (0.88, 160, 0.72, 0.2, 0.9), (0.8, 108, 0.62, 0.17, 1.4),
    (0.9, 262, 1.45, 0.31, 0.66), (0.87, 288, 0.9, 0.22, 0.95), (0.92, 238, 0.95, 0.23, 0.6), (0.9, 312, 0.6, 0.17, 0.8),
)


def grown(f, p, m, skin):
    """On both shoulders and round the neck."""
    up = m[:3, 2]
    for i, (u, a, long, wide, lean) in enumerate(CLUSTER):
        q = skin.frame(u, a)
        crystal(f, q[:3, 3] - q[:3, 2] * 0.1, unit(up + q[:3, 2] * lean + q[:3, 0] * 0.16 * math.sin(i * 2.4)), long, wide, 37 * i)
    # A crust between them
    for i in range(16):
        q = skin.frame(0.8 + 0.09 * ((i * 7) % 5) / 4, (84 + 86 * i / 7) if i < 8 else (230 + 80 * (i - 8) / 7))
        crystal(f, q[:3, 3] - q[:3, 2] * 0.06, unit(q[:3, 2] + up * 0.5), 0.26, 0.13, 50 * i)


def studded(f, limb, s):
    """A few on the outside of the upper arm, where it hung lowest in the tank."""
    for i, (u, a, long) in enumerate(((0.2, 60, 0.5), (0.27, 100, 0.66), (0.33, 140, 0.42), (0.38, 84, 0.36), (0.22, 196, 0.5), (0.3, 172, 0.62),
        (0.4, 188, 0.36))):
        q = limb.frame(u, a)
        crystal(f, q[:3, 3] - q[:3, 2] * 0.06, unit(q[:3, 2] + v(0, 0, 0.7)), long, 0.15, 41 * i)


def crested(f):
    """And on the crown of the helmet, behind the valve."""
    for i, (x, y, z, dx, dy, long, wide) in enumerate(((-0.36, -0.12, 0.88, -0.4, -0.12, 0.72, 0.19), (-0.52, 0.24, 0.8, -0.6, 0.4, 0.56, 0.16),
        (-0.22, -0.42, 0.85, -0.2, -0.6, 0.6, 0.17),
                                                       (-0.02, -0.62, 0.74, 0.0, -0.95, 0.4, 0.13), (-0.2, 0.42, 0.85, -0.1, 0.6, 0.52, 0.16))):
        crystal(f, (x, y, z), (dx, dy, 1.0), long, wide, 29 * i)


def rooted(f, up, s):
    """Small ones round the boots, as in the corners of a tank."""
    for i in range(9):
        a = i / 9 * TAU + 0.35
        c, q = math.cos(a), math.sin(a)
        crystal(f, ((0.78 if c > 0 else 0.55) * c, 0.4 * q, 0.2), (0.75 * c, 0.75 * q, 0.75), 0.3 + 0.16 * ((i * 5) % 3) / 2, 0.12, 33 * i)


FOES["diver_bluestone"] = dict(
    make=functools.partial(diver, GROWN=grown, CREST=crested, CRUST=rooted, CAP=studded), clips=MOVES, room=(100, 12, 18), hand=["--glow", 0], **VIEW,
    stuffs={
        **STUFFS,
        "lead": stuff((222, 128, 80), (82, 28, 14), 1.0, 0.45),
        "lead2": stuff((242, 158, 100), (92, 34, 14), 1.0, 0.4),
        "lead3": stuff((198, 104, 66), (74, 24, 14), 1.0, 0.5),
        "solder": stuff((122, 200, 176), (20, 72, 66), 1.0, 0.2, 0.75),
        "dark": stuff((112, 92, 104), (32, 20, 30), 1.0, 0.5),
        "rubber": stuff((74, 86, 126), (16, 20, 42), 1.0, 0.42, 0.85),
        "strap": stuff((92, 62, 60), (34, 18, 22), 1.0, 0.4),
        "blue": stuff((74, 144, 246), (10, 32, 96), 1.0, 0.15),
        "blue2": stuff((48, 112, 232), (8, 22, 80), 1.0, 0.2, 1.0, True),
        "blue3": stuff((104, 178, 255), (16, 48, 112), 1.0, 0.1, 1.0, True),
        "blueedge": stuff((190, 228, 255), (24, 60, 120), 0.9, 0.0, 1.0, True),
        "deep": stuff((18, 42, 92), (8, 18, 46), 1.0, 0.0, 0.6),
        "fumedark": stuff((34, 66, 120), (12, 24, 56), 1.0, 0.3, 0.7),
        "fume": stuff((70, 140, 220), (20, 50, 110), 1.0, 0.0, 0.4, True),
        "fume2": stuff((136, 206, 248), (30, 80, 130), 1.0, 0.0, 0.3, True),
        "eye": stuff((232, 250, 255), (40, 90, 130), 0.8, 0.0, 0.5, True),
        "vapour": stuff((160, 214, 250), (28, 62, 104), 0.9, 0.0, 0.0),
        "vapour2": stuff((98, 160, 224), (28, 62, 104), 1.0, 0.0, 0.0),
        "stroke": stuff((28, 50, 92), (16, 32, 66), 1.0, 0.0, 0.0),
    },
)
