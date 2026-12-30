"""The wort cooler, awake. Hot wort falls from a gutter in long strips over a rack of ten tin pipes with cold water in them, and a tray catches it.
The pipes with their copper bends are the ribs of a warthog, the gutter runs along his spine, the tray is his belly, and the funnels that fill the
gutter are his mane. Two brass taps make the tusks, his warts are drops of wort, and he carries the thermometer on his tail.

The wort never stops. `flow` is how far it has run, `run` how much of it there is, and the lights on it move down by whole steps in a loop.
"""

from __future__ import annotations

import math

import numpy as np

from clock import at, bent, turned
from dray import hull
from kit import TAU, Foe, aim, curve, frames, keys, move, scale, stuff, turn, unit, v
from steam import drift, facing, wisp
from still import play

VIEW = dict(yaw=35, raised=9)
SHEET = facing(**VIEW)
NONE = 1e-4

# As the body stands at rest, with the floor at z = 0
MIDDLE = v(0.3, 0, 1.3)  # what the body turns about
NAPE = v(-0.86, 0, 1.86)  # and the head
PIPES, FAT = 10, 0.09  # how many lie on one another, and how thick they are
HIPS = (v(-0.6, 0.56, 1.06), v(1.12, 0.54, 1.04))  # fore and hind, on the far side
STAND = (v(-0.66, 0.62, 0.0), v(1.24, 0.6, 0.0))
THIGH, SHIN, ANKLE = 0.5, 0.42, 0.2
FUNNELS = 7
PUFFS = 6

REST = dict(
    body=(0.0, 0.0, 0.0),  # out of its place
    pitch=0.0,  # degrees that the shoulders go up
    roll=0.0,  # toward the viewer
    twist=0.0,  # toward the viewer
    nod=-14.0,  # degrees that the snout is up
    look=12.0,
    gape=0.0,
    ears=0.0,  # 1 is laid back
    lids=(0.12, 0.12),
    gaze=(0.1, 0.0),
    feet=((0.0, 0.0, 0.0, 0.0),) * 4,  # near fore, far fore, near hind, far hind: out of its place along x, y and z, and degrees that the toe is up
    tail=(0.0, 0.0),  # degrees that it leans back, and more of them at its end
    mane=0.0,  # how far the funnels sway
    heat=0.45,  # how high the thermometer stands, 0..1
    flow=0.0,
    run=1.0,
    leak=0.0,  # 0..1: how strong the jet from the burst pipe is
    puddle=0.0,
    puffs=(),
)


# ---------------------------------------------------------------------------------------------------------------------
# The cooler
# ---------------------------------------------------------------------------------------------------------------------
def around(t, out=0.0):
    """The outline of the pipe at height `t` (0 the lowest, 1 the highest): half its width, half its length, and where its middle is."""
    wide, long = np.interp(t, [0, 0.2, 0.45, 0.75, 1], [0.66, 0.8, 0.84, 0.68, 0.36]), \
        np.interp(t, [0, 0.2, 0.45, 0.75, 1], [1.16, 1.26, 1.3, 1.2, 0.94])
    return wide + out, long + out, np.interp(t, [0, 0.5, 1], [0.28, 0.26, 0.12])


def rib(t, a, out=0.0):
    """A point of that pipe, `a` radians round it: pi is the breast, 1.5 pi the middle of the near flank."""
    wide, long, mid = around(t, out)
    c, s = math.cos(a), math.sin(a)
    x = mid + long * math.copysign(abs(c) ** 0.82, c)
    lean = (x + 1.0) / 2.5  # high at the shoulders, low behind
    return v(x, wide * math.copysign(abs(s) ** 0.82, s), (1.27 + (2.62 - 1.27) * t) * (1 - lean) + (1.22 + (2.08 - 1.22) * t) * lean)


def over(x, n=45, low=0.0):
    """The way of a strip of wort that hangs down at `x`, from the lip of the gutter over the pipes, and how high every point of it is."""
    t, way = np.linspace(1.12, low, n), []
    for q in t:
        out = FAT * (1.0 + 0.02 * abs(math.cos(math.pi * q * (PIPES - 1)))) + 0.02
        _, long, mid = around(q, out)
        c = min(abs(x - mid) / long, 0.97) ** (1 / 0.82)
        way.append(rib(q, math.pi + math.acos(math.copysign(c, mid - x)), out))
    return np.array(way), t


def stack(f):
    """The pipes, tin on the flanks and copper where they turn round, in a golden frame. Behind them it is dark."""
    hull(f, "core", [(-1.0, 1.75, 0.3, 0.4), (-0.8, 1.8, 0.55, 0.62), (-0.3, 1.8, 0.7, 0.68), (0.4, 1.7, 0.72, 0.58), (1.1, 1.6, 0.6, 0.45),
                     (1.42, 1.55, 0.3, 0.3)], 36, 24)
    ends = 0.23 * math.pi
    for j in range(PIPES):
        t = j / (PIPES - 1)
        for mat, a, b in (("tin", math.pi + ends, TAU - ends), ("tin", ends, math.pi - ends), ("copper", -ends, ends),
                          ("copper", math.pi - ends, math.pi + ends)):
            way = np.array([rib(t, q, 0.0 if mat == "tin" else 0.02) for q in np.linspace(a, b, 24 if mat == "tin" else 17)])
            with f.turning("z", 0, lit=move(-8, -8, 0)):  # out of the shadow of the strips, or the tin would be as dark as iron
                f.tube(mat, way, [FAT * (1.12 - 0.34 * (q[0] + 1.0) / 2.5) for q in way], 16, up=(0, 0, 1), caps=False)
    for a in (1.23, 1.77):
        for s in (-1, 1):
            q = a * math.pi if s < 0 else (2 - a) * math.pi
            f.ribbon("gold", np.array([rib(t, q, FAT + 0.03) for t in np.linspace(1.06, 0, 15)]), 0.15, 0.06, side=(1, 0, 0))
            for t in (0.1, 0.38, 0.66, 0.92):
                f.rivets("copper", [rib(t, q, FAT + 0.06)], 0.045, (0, s, 0.1))


STRIPS = ((-0.6, 0.0), (-0.36, 0.42), (-0.1, 0.0), (0.16, 0.0), (0.4, 0.55), (0.62, 0.0), (0.84, 0.3), (1.05, 0.0))


def wort(f, p):
    """The strips. Some end halfway, where a pipe takes all of it, and lights run down on them."""
    for k, (x, low) in enumerate(STRIPS):
        way, t = over(x, low=low)
        wave = 0.5 + 0.5 * np.sin(TAU * (t * 2 + p["flow"] + k * 0.37))
        # When it gives out, the strips let go of the gutter, and the lowest part dries last
        far = np.clip((p["run"] * 1.3 - t) * 9, 0, 1) if p["run"] < 1 else 1.0
        end = np.clip((t - low) * 14 + 0.45, 0, 1) if low else 1.0
        way = way + v(0, 0.3, 0) * np.reshape(1 - far, (-1, 1))  # what is dry is gone behind the pipes
        wide = np.maximum((0.125 + 0.04 * wave) * (0.9 if k % 2 else 1.15) * end * far, 0.002)
        f.ribbon("wort", way, wide, 0.04, side=(1, 0, 0))
        f.ribbon("shine", way, np.maximum(0.055 * wave**4 * end * far, 0.001), 0.012, side=(1, 0, 0), u=(-1.0, 0.0), lift=0.026)


def tray(f, p):
    """The belly: a copper tray that is always full to the brim."""
    with f.frame(move(0.28, 0, 0), scale(1.46, 1, 1)):
        f.lathe("copper", [(0.1, 0.9), (0.62, 0.92), (0.82, 1.0), (0.92, 1.13), (0.97, 1.24), (1.02, 1.25), (1.02, 1.3), (0.93, 1.3), (0.88, 1.2)],
                56, crease=30)
        f.lathe("wort", [(0.95, 1.275), (0.3, 1.276)][::-1], 48)
        f.lathe("brass", [(0.91, 1.075), (0.945, 1.08), (0.96, 1.14), (0.925, 1.145)], 56)
    # It runs over a little: drops that grow on the rim, let go and fall
    for k, a in enumerate((1.2, 1.43, 1.64)):
        q = v(0.28 + 1.5 * math.cos(a * math.pi), 1.02 * math.sin(a * math.pi), 1.24)
        t = (p["flow"] / 2 + k * 0.33) % 1.0
        grow, sink = min(t / 0.55, 1.0), max(t - 0.6, 0.0) / 0.4
        size = 0.07 * grow * (p["run"] > 0.8) * (sink < 0.97)
        with f.passing(move(*(q - v(0, 0, 0.09 * grow + 1.1 * sink**2))), scale(max(size, NONE))):
            f.lathe("wort", [(0.05, -1.0), (0.6, -0.8), (0.95, -0.3), (0.95, 0.1), (0.6, 0.7), (0.25, 1.4), (0.02, 2.1)], 14, crease=80)


def funnel(f, high):
    """A copper funnel with wort in it."""
    with f.frame(scale(high)):
        f.lathe("copper", [(0.1, 0.0), (0.11, 0.3), (0.16, 0.4), (0.46, 0.9), (0.52, 0.92), (0.52, 1.0), (0.44, 1.0), (0.2, 0.62)], 22, crease=30)
        f.lathe("brass", [(0.1, 0.24), (0.19, 0.25), (0.19, 0.35), (0.1, 0.36)], 16)
        f.ball("wort", (0, 0, 0.93), (0.45, 0.45, 0.03), 20)


def mane(f, p):
    """The gutter along his back, full to the brim, and the row of funnels in it. They stand up like bristles, the highest on the shoulders."""
    spine = curve([(-0.98, 0, 2.6), (-0.7, 0, 2.74), (-0.2, 0, 2.66), (0.5, 0, 2.42), (1.08, 0, 2.2)], 40)
    f.ribbon("gold", spine, [0.4, 0.62, 0.72, 0.72, 0.6], 0.17)
    f.ribbon("wort", spine[1:-1], [0.32, 0.54, 0.64, 0.64, 0.52], 0.02, lift=0.09)
    # Each would stand in the shadow of the one before
    for i in range(FUNNELS):
        u = (i + 0.3) / FUNNELS
        q = spine[int(u * 39)]
        high = float(np.interp(u, [0, 0.2, 0.45, 1], [0.5, 0.64, 0.54, 0.3])) * (1 - 0.1 * (i % 2))
        with f.frame(move(*q), turn("y", -26 + 58 * u + p["mane"] * math.sin(i * 0.9 + 0.5)), turn("x", 9 * (-1) ** i)), \
                f.turning("z", 0, lit=move(-8, -8, 3)):
            funnel(f, high)


# ---------------------------------------------------------------------------------------------------------------------
# The hog
# ---------------------------------------------------------------------------------------------------------------------
def leg(f, hip, foot, tip, s, front, heading):
    """Two short pipes with an elbow, on a cloven hoof."""
    ankle0 = foot + v(0, 0, ANKLE)
    for t in np.linspace(0, 3, 61):
        knee, ankle = bent(hip, ankle0, THIGH, SHIN, heading @ v(-front, 0.25 * s, t + 0.02))
        if knee[2] > 0.17:
            break
    turned(f, "tin", hip, knee, [(0.2, 0), (0.24, 0.15), (0.19, 0.5), (0.1, 1)], 20)
    turned(f, "copper", knee, ankle, [(0.085, 0), (0.085, 0.8), (0.1, 1)], 16)
    f.ball("brass", knee, 0.135, 18)
    m = np.eye(4)
    m[:3, :3] = heading
    with f.frame(move(*ankle), m, turn("y", tip)):
        f.lathe("brass", [(0.08, -0.06), (0.15, -0.05), (0.15, 0.03), (0.08, 0.05)], 20)
        for k in (-1, 1):
            f.plate("hoof",
                    [(0.17, k * 0.015), (-0.26, k * 0.03), (-0.34, k * 0.08), (-0.31, k * 0.15), (-0.14, k * 0.2), (0.08, k * 0.2), (0.17, k * 0.14)],
                    0.15, -ANKLE + 0.075)


def eye(f, p, s, lid):
    r = 0.215
    with f.frame(aim((-0.4, s * 0.31, 0.38), (-0.8, s * 0.5, 0.36))):
        f.lathe("hole", [(0.05, -0.12), (0.27, -0.1), (0.265, 0.0), (0.21, 0.05), (0.05, 0.03)], 26)
        f.ball("white", (0, 0, 0), r, 26)
        side, up = p["gaze"]
        with f.frame(turn("x", s * 6 - side * 40), turn("y", up * 40)):
            f.ball("pupil", (0, 0, r * 0.8), (0.1, 0.09, 0.06), 18)
            f.ball("white", (0.045, 0.03, r * 1.02), (0.03, 0.03, 0.014), 10)
        q = r * 1.13
        # The upper lid turns about a line from corner to corner. Spinning, or it would come out of the head as dark as it was in there
        with f.frame(turn("z", -s * 16), turn("x", -90)), f.spinning("z", 45 - 115 * lid):
            f.lathe("lid", [(q * max(math.cos(t), 0.03), q * math.sin(t)) for t in np.linspace(-math.pi / 2, math.pi / 2, 17)], 20, arc=(-90, 90),
                    crease=170)
            f.tube("pupil", [(0, -q * math.cos(t), q * math.sin(t)) for t in np.linspace(-1.35, 1.35, 15)], [0.008, 0.024, 0.026, 0.024, 0.008], 8)


def tusk(f, s):
    """A tap that is bent upward. It drips, and the drop stands on it like a point."""
    way = curve([(-1.02, s * 0.24, -0.22), (-1.14, s * 0.5, -0.27), (-1.36, s * 0.72, -0.14), (-1.5, s * 0.74, 0.14), (-1.46, s * 0.66, 0.42)], 26)
    f.tube("tap", way, [0.12, 0.115, 0.105, 0.09, 0.075], 18)
    m = frames(way)
    for i, r in ((4, 0.165), (13, 0.135), (24, 0.12)):
        with f.frame(m[i]):
            f.lathe("brass", [(0.07, -0.035), (r, -0.03), (r, 0.03), (0.07, 0.035)], 20)
    with f.frame(m[-1]):
        f.lathe("wort", [(0.03, -0.02), (0.075, 0.0), (0.07, 0.08), (0.035, 0.17), (0.008, 0.25)], 14, crease=80)
    # Its key
    with f.frame(move(*way[9]), turn("x", s * 24)):
        f.rod("brass", (0, 0, 0.04), (0, 0, 0.24), 0.035, segs=10)
        f.rod("brass", (-0.13, 0, 0.25), (0.13, 0, 0.25), 0.04, segs=10)
        for x in (-0.13, 0.13):
            f.ball("brass", (x, 0, 0.25), 0.055, 12)


def head(f, p):
    """A copper kettle drawn out to a snout, and a pipe flange for a nose."""
    hull(f, "copper",
         [(0.3, 0.02, 0.3, 0.34), (0.05, 0.02, 0.52, 0.52), (-0.32, 0.0, 0.56, 0.52), (-0.7, -0.07, 0.43, 0.4), (-1.05, -0.1, 0.32, 0.29),
                       (-1.32, -0.1, 0.32, 0.28), (-1.48, -0.1, 0.36, 0.32)], 36, 34, 0.9)
    with f.frame(move(-0.25, 0, -0.34), turn("y", -p["gape"])):
        hull(f, "copper2",
             [(0.12, -0.04, 0.2, 0.12), (-0.2, -0.08, 0.36, 0.16), (-0.62, -0.05, 0.26, 0.11), (-0.98, -0.02, 0.2, 0.09),
              (-1.08, -0.01, 0.08, 0.04)], 28, 18, 0.9)
        f.block("maw", (0.9, 0.36, 0.05), (-0.5, 0, 0.05))
    # The seam of the kettle, riveted
    top = curve([(0.2, 0, 0.46), (-0.05, 0, 0.555), (-0.32, 0, 0.53), (-0.7, 0, 0.34), (-1.05, 0, 0.2), (-1.4, 0, 0.2)], 18)
    f.ribbon("copper2", top, [0.2, 0.2, 0.16, 0.14], 0.04)
    for q in top[2:-1:2]:
        for y in (-0.045, 0.045):
            f.rivets("brass", [q + v(0, y, 0.02)], 0.026)
    with f.frame(move(-1.47, 0, -0.1), turn("y", -90)):
        f.lathe("snout", [(0.05, -0.05), (0.4, -0.05), (0.43, -0.01), (0.43, 0.08), (0.37, 0.13), (0.05, 0.14)], 36, crease=30)
        f.ball("snout", (0, 0, 0.13), (0.08, 0.08, 0.02), 14)
        for i in range(8):
            a = (i + 0.5) / 8 * TAU
            f.rivets("brass", [(math.cos(a) * 0.345, math.sin(a) * 0.345, 0.125)], 0.04)
        for s in (-1, 1):
            f.ball("hole", (0.01, s * 0.13, 0.135), (0.115, 0.068, 0.03), 18, m=turn("z", s * 14))
    for s in (-1, 1):
        # Warts: drops of wort under brass collars
        for x, y, z, r, way in ((-0.42, 0.55, -0.12, 0.15, (-0.3, 1, -0.1)), (-0.8, 0.4, 0.02, 0.105, (-0.4, 1, 0.3)),
                                (-0.08, 0.55, 0.12, 0.09, (0.1, 1, 0.2))):
            with f.frame(aim((x, s * y, z), (way[0], s * way[1], way[2]))):
                f.lathe("brass", [(0.05, -0.08), (r * 1.3, -0.05), (r * 1.3, 0.02), (r, 0.045), (0.05, 0.04)], 22)
                f.ball("wort", (0, 0, 0.03), (r, r, r * 0.95), 20)
                f.ball("shine", (r * 0.42, -s * r * 0.25, r * 0.86), (r * 0.2, r * 0.2, r * 0.1), 10)
        tusk(f, s)
        # The brow is a strap that comes down to the nose
        f.beam("copper2", (-0.72, s * 0.1, 0.42), (-0.32, s * 0.51, 0.59), 0.14, 0.12, bevel=0.035)
        back = p["ears"]
        with f.frame(move(0.1, s * 0.4, 0.36), turn("x", -s * (52 + 10 * back)), turn("y", 24 + 46 * back), turn("z", s * 34)):
            leaf = [(0.0, 0.0, 0.08), (-0.03, 0.16, 0.17), (-0.02, 0.34, 0.15), (0.02, 0.5, 0.07), (0.05, 0.6, 0.01)]
            f.ribbon("copper", curve([(x, 0, z) for x, z, _ in leaf], 14), [2 * w for *_, w in leaf], 0.05)
            f.ribbon("snout", curve([(x - 0.035, 0, z) for x, z, _ in leaf[:-1]], 12), [1.2 * w for *_, w in leaf[:-1]], 0.02)
    for s, lid in zip((-1, 1), p["lids"]):
        eye(f, p, s, lid)


def tail(f, p):
    """A thin pipe that stands straight up and has the thermometer at its end."""
    lean, more = p["tail"]
    q, way = v(1.42, 0, 2.0), []
    n = 24
    for i in range(n):
        way.append(q)
        u = i / (n - 1)
        a = math.radians(60 * max(1 - u * 5, 0) + 4 + lean * u + more * u * u)
        q = q + v(math.sin(a), 0, math.cos(a)) * 1.2 / n
    f.tube("copper", way, 0.05, 12)
    d = unit(way[-1] - way[-2])
    side = np.cross(d, v(0, -1, 0))
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = side, d, np.cross(side, d), way[-1]  # a sheet that faces the near side, y along the tail
    with f.frame(m, turn("y", -28)):
        f.block("gold", (0.3, 0.74, 0.08), (0, 0.37, 0), 0.03)
        f.block("cream", (0.21, 0.64, 0.03), (0, 0.37, 0.04))
        for i in range(5):
            f.block("hole", (0.06, 0.016, 0.01), (0.065, 0.2 + 0.1 * i, 0.058))
        f.ball("mercury", (-0.02, 0.13, 0.06), (0.065, 0.065, 0.035), 16)
        with f.frame(move(-0.02, 0.14, 0.06), scale(1, max(p["heat"], 0.02), 1)):
            f.block("mercury", (0.05, 0.5, 0.025), (0, 0.25, 0))


def spill(f, p, body):
    """The jet from a burst pipe, and the pool that it makes."""
    k, there = p["leak"], p["leak"] > 0.01
    a, g = at(body, -0.2, -0.95, 1.9), 2.6
    to = body[:3, :3] @ v(0.84, -0.45, 1.25) * k
    end = max((to[2] + math.sqrt(to[2] ** 2 + 4 * g * max(a[2] - 0.05, 0.1))) / (2 * g), 0.05)
    way = [a + to * t - v(0, 0, g * t * t) for t in np.linspace(0, end, 16)]
    f.tube("wort", way if there else [a + v(0, 0, 1e-5 * i) for i in range(16)],
           [q * (k if there else NONE) for q in (0.07, 0.085, 0.1, 0.12, 0.13)], 14)
    for i in range(6):
        w = i / 6 * TAU + p["flow"] * 7
        q = way[-1] + v(math.cos(w) * 0.3, math.sin(w) * 0.2, 0.1 + 0.14 * abs(math.sin(w * 2 + p["flow"] * 9)))
        with f.frame(move(*(q if there else a)), scale(max(0.055 * k * (1 + i % 2 * 0.4), NONE))):
            f.ball("wort", (0, 0, 0), 1.0, 10)
    a = np.linspace(0, TAU, 64, endpoint=False)
    r = 1 + 0.1 * np.sin(a * 3 + 1) + 0.07 * np.sin(a * 5 + 2) + 0.04 * np.sin(a * 8)
    size = p["puddle"]
    with f.frame(move(-0.3, 0.25, 0.012), scale(max(size, NONE), max(size, NONE), 1 if size > 0 else NONE)):
        f.plate("wort", np.stack([np.cos(a) * r * 2.15, np.sin(a) * r * 1.05], 1), 0.02)
        for x0, x1, y in ((-1.7, -0.7, -0.62), (-0.2, 0.9, -0.88), (1.1, 1.8, -0.45)):
            f.ribbon("shine", curve([(x0, y, 0.014), ((x0 + x1) / 2, y - 0.07, 0.014), (x1, y, 0.014)], 9), [0.01, 0.07, 0.01], 0.006)


def hog(**change):
    p = {**REST, **change}
    f = Foe()
    heading = turn("z", p["twist"])[:3, :3]
    body = move(*(MIDDLE + v(*p["body"]))) @ turn("z", p["twist"]) @ turn("x", p["roll"]) @ turn("y", p["pitch"]) @ move(*-MIDDLE)
    skull = body @ move(*NAPE) @ turn("z", p["look"]) @ turn("y", p["nod"] - p["pitch"]) @ scale(1.08)
    for i, (fx, fy, fz, tip) in enumerate(p["feet"]):
        k, s = i // 2, -1 if i % 2 == 0 else 1
        leg(f, at(body, *(HIPS[k] * v(1, s, 1))), STAND[k] * v(1, s, 1) + v(fx, fy, fz), tip, s, 1 if k == 0 else -1, heading)
    with f.frame(body):
        stack(f)
        wort(f, p)
        tray(f, p)
        mane(f, p)
        tail(f, p)
        # The neck: three rings of tin
        for i in range(3):
            with f.frame(move(-0.86 - 0.08 * i, 0, 1.86 - 0.02 * i), turn("y", -76)):
                a = np.linspace(0, TAU, 41)
                f.tube("tin", np.stack([np.cos(a) * (0.62 - 0.03 * i), np.sin(a) * (0.6 - 0.03 * i), a * 0], 1), 0.085, 12, up=(0, 0, 1), caps=False)
    with f.frame(skull):
        head(f, p)
    spill(f, p, body)
    places = {"near": at(skull, -1.7, -0.14, -0.05), "far": at(skull, -1.7, 0.14, -0.05), "back": at(body, 0.2, 0, 3.05),
              "leak": at(body, -0.2, -1.0, 1.9)}
    for i in range(PUFFS):
        q, age, size, right, up, lean = p["puffs"][i] if i < len(p["puffs"]) and p["puffs"][i][2] > 0 else ("back", 0.0, 0.0, 0, 0, 0)
        far = 1 - (1 - age) ** 1.7
        wisp(f, SHEET, drift(SHEET, places[q] if isinstance(q, str) else q, right * far, up * far) + SHEET[:3, 2] * 0.3, size, age, seed=i + 3,
             lean=lean)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How he moves
# ---------------------------------------------------------------------------------------------------------------------
def puff(i, first, last, *rest):
    """A cloud that lives from frame `first` to frame `last`."""
    where, size, right, up, lean = rest
    age = (i - first) / (last - first)
    return (where, min(max(age, 0.0), 1.0), size if 0 < age < 1 else 0.0, right, up, lean)


STILL = (0.0, 0.0, 0.0, 0.0)


def idle(i):
    """The wort runs and steams, and he paws the floor like one who is about to charge."""
    w = i / 24 * TAU
    p = keys(i,
             dict(paw=[(0, STILL), (2, STILL), (5, (-0.1, 0, 0.26, -14)), (8, (-0.3, 0, 0, 0)), (12.5, (0.3, 0, 0, 0)), (15, (0.16, 0, 0.2, -30)),
                       (18, STILL)],
                     dip=[(0, 0.0), (8, 1.0), (13, 1.0), (19, 0.0)], ears=[(0, 0.0), (12, 0.3), (14, -0.15), (16, 0.25), (19, 0.0)]))
    shut = 0.8 if i == 21 else 0.45 if i in (20, 22) else 0.0
    return dict(flow=i / 24 * 2, nod=REST["nod"] - 6 * p["dip"], body=(0.05 * p["dip"], 0.0, -0.03 * p["dip"]), pitch=-1.2 * p["dip"],
                feet=(p["paw"], STILL, STILL, STILL), ears=p["ears"], lids=tuple(q + shut for q in REST["lids"]),
                tail=(4 * math.sin(w), 9 * math.sin(w - 0.9)),
                mane=1.5 * math.sin(w - 0.5), heat=REST["heat"] + 0.05 * math.sin(w),
                puffs=(puff(i, 1, 21, "back", 0.4, 0.3, 0.55, 40), puff(i, 11, 20, "far", 0.3, -0.45, 0.12, 165)))


START = {**REST, **idle(0)}


def carried(p, *feet):
    """The feet go with the body, and out of their place below it by `feet`; a height of 0 is the floor."""
    x, y, _ = p["body"]
    return {**p, "feet": tuple((x + a, y + b, c, d) for a, b, c, d in feet)}


def hit(i):
    """He squeals and slithers back a step; the wort leaps in the funnels and the thermometer jumps."""
    up = carried(dict(body=(0.2, 0.0, 0.06), pitch=10.0, twist=5.0, roll=3.0, nod=20.0, look=22.0, gape=26.0, ears=1.0, lids=(-0.1, -0.1),
                      gaze=(-0.2, 0.3),
                      tail=(-14.0, -6.0), mane=16.0, heat=0.95), (-0.1, 0.0, 0.2, -20.0), (-0.16, 0.0, 0.26, -24.0), (-0.06, 0, 0, 0),
                 (-0.06, 0, 0, 0))
    back = carried(dict(body=(0.24, 0.0, -0.12), pitch=-3.0, twist=3.0, roll=-2.0, nod=-4.0, look=18.0, gape=8.0, ears=0.8, lids=(0.85, 0.8),
                        gaze=(0.0, 0.0),
                        tail=(-14.0, -24.0), mane=-10.0, heat=0.9), (-0.2, 0, 0, 0), (-0.24, 0, 0, 0), (-0.1, 0, 0, 0), (-0.1, 0, 0, 0))
    beyond = dict(body=(-0.03, 0.0, 0.0), pitch=1.0, nod=-18.0, look=10.0, gape=0.0, ears=0.4, lids=(0.36, 0.36), gaze=(0.2, 0.0), tail=(6.0, 10.0),
                  mane=5.0, heat=0.6)
    return play(i, START, [(0, {}), (1, up), (3, back), (5, beyond), (7, {})], flow=START["flow"] + 2 * i / 7,
                puffs=(puff(i, 0, 7, "back", 0.62, 0.4, 0.4, 40), puff(i, 0, 6.5, "near", 0.34, -0.7, 0.35, 160)))


def strike(i):
    """He draws back, charges with his head down, tusks first, and throws them up when they are under the hero."""
    low = carried(dict(body=(0.24, 0.0, -0.16), pitch=-4.0, nod=-30.0, look=6.0, ears=0.8, lids=(0.36, 0.36), gaze=(0.3, 0.2), tail=(-8.0, -8.0),
                       mane=-6.0, heat=0.7),
                  (-0.1, 0, 0, 0), (-0.32, 0, 0, 0), (-0.3, 0, 0, 0), (-0.22, 0, 0, 0))
    leap = carried(dict(body=(-0.2, 0.0, 0.08), pitch=9.0, nod=-22.0, look=6.0, ears=1.0, lids=(0.2, 0.2), gaze=(0.3, 0.1), tail=(-2.0, 0.0),
                        mane=12.0, heat=0.8),
                   (0.0, 0.0, 0.34, -40.0), (-0.2, 0.0, 0.42, -30.0), (0.3, 0, 0.02, -24.0), (0.34, 0, 0.04, -30.0))
    fly = carried(dict(body=(-0.42, 0.28, 0.12), pitch=1.0, nod=-28.0, look=6.0, ears=1.1, lids=(0.14, 0.14), gaze=(0.3, 0.1), tail=(18.0, 22.0),
                       mane=16.0, heat=0.9),
                  (-0.42, 0.0, 0.26, 10.0), (-0.46, 0.0, 0.3, 14.0), (0.4, 0.0, 0.26, -60.0), (0.42, 0.0, 0.3, -64.0))
    ram = carried(dict(body=(-0.48, 0.42, -0.04), pitch=-5.0, nod=-31.0, look=8.0, ears=1.1, lids=(0.1, 0.1), gaze=(0.3, 0.2), tail=(24.0, 24.0),
                       mane=14.0, heat=1.0),
                  (-0.3, 0.0, 0.05, 6.0), (-0.34, 0.0, 0.08, 10.0), (0.24, 0.0, 0.22, -56.0), (0.3, 0.0, 0.26, -60.0))
    toss = carried(dict(body=(-0.55, 0.42, -0.04), pitch=9.0, nod=26.0, look=16.0, gape=20.0, ears=0.6, lids=(0.0, 0.0), gaze=(0.3, 0.2),
                        tail=(-14.0, -22.0), mane=-14.0,
                        heat=1.0), (-0.16, 0.0, 0.0, 0.0), (-0.22, 0.0, 0.0, 0.0), (-0.12, 0.0, 0.0, 0.0), (-0.06, 0.0, 0.0, 0.0))
    back = carried(dict(body=(-0.26, 0.14, 0.05), pitch=2.0, nod=-6.0, look=14.0, gape=4.0, ears=0.4, lids=(0.2, 0.2), tail=(8.0, 10.0), mane=6.0,
                        heat=0.8),
                   (0.0, 0.0, 0.14, -10.0), (-0.2, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 0.0), (0.06, 0.0, 0.12, -14.0))
    return play(i, START, [(0, {}), (2, low), (4, leap), (5.6, fly), (7, ram), (9, toss), (11, back), (13, {})], flow=START["flow"] + 4 * i / 13,
                puffs=(puff(i, 1, 7, "back", 0.5, 0.9, 0.1, 20), puff(i, 1.6, 6.6, "near", 0.36, 0.9, 0.0, 10),
                       puff(i, 7.4, 13, "far", 0.44, 0.1, 0.55, 70),
                       puff(i, 3, 8, (1.35, -0.4, 0.2), 0.3, -0.1, 0.25, 60)))


def fall(i):
    """A pipe bursts. He looks round at the jet, his feet go from under him on his own wort, and he slides on his belly until he lies still."""
    burst = carried(dict(body=(0.08, 0.0, 0.05), pitch=5.0, roll=-3.0, nod=8.0, look=26.0, gape=20.0, ears=0.6, lids=(-0.1, -0.1), gaze=(-0.3, 0.2),
                         tail=(-8.0, -4.0), mane=12.0,
                         heat=1.0, leak=0.5), (-0.08, 0, 0, 0), (-0.08, 0, 0, 0), (-0.08, 0, 0, 0), (-0.08, 0, 0, 0))
    stare = dict(body=(0.04, 0.0, -0.05), pitch=0.0, roll=-2.0, nod=-8.0, look=48.0, gape=6.0, ears=0.1, lids=(-0.06, -0.06), gaze=(-0.75, 0.0),
                 tail=(4.0, 6.0), mane=-6.0,
                 heat=0.9, leak=1.0, run=0.95)
    slip = dict(body=(-0.05, 0.0, -0.26), pitch=-7.0, roll=4.0, nod=2.0, look=30.0, gape=24.0, ears=0.9, lids=(-0.1, -0.1), gaze=(0.0, -0.2),
                tail=(6.0, 8.0), mane=10.0,
                heat=0.8, leak=1.0, run=0.7,
                feet=((-0.42, -0.12, 0.0, 14.0), (-0.5, 0.26, 0.0, 14.0), (0.12, -0.06, 0.0, 0.0), (0.24, 0.12, 0.0, -10.0)))
    splay = ((-0.5, -0.06, 0.05, 70.0), (-0.56, 0.3, 0.02, 70.0), (0.36, -0.1, 0.05, -70.0), (0.46, 0.24, 0.05, -70.0))
    flop = carried(dict(body=(-0.3, 0.0, -0.87), pitch=0.0, roll=0.0, nod=-4.0, look=20.0, gape=12.0, ears=0.4, lids=(0.7, 0.7), gaze=(0.0, 0.0),
                        tail=(-10.0, -30.0), mane=-16.0,
                        heat=0.6, leak=0.8, run=0.5), *splay)
    bounce = carried({**flop, "body": (-0.44, 0.0, -0.78), "twist": 3.0, "nod": 8.0, "lids": (0.1, 0.1), "tail": (10.0, 20.0), "mane": 10.0,
                      "leak": 0.6, "run": 0.4}, *splay)
    slide = carried(dict(body=(-0.68, 0.0, -0.86), pitch=0.0, roll=0.0, twist=9.0, nod=-7.0, look=14.0, gape=4.0, ears=0.8, lids=(0.4, 0.4),
                         gaze=(0.0, -0.2), tail=(40.0, 40.0),
                         mane=8.0, heat=0.25, leak=0.3, run=0.2), *splay)
    # At last he rolls on his side, and the near legs stick out
    rest = {**slide, "body": (-0.72, 0.1, -0.72), "roll": -20.0, "twist": 9.0, "nod": -16.0, "look": 6.0, "gape": 5.0, "ears": 1.2,
            "lids": (0.78, 0.78), "tail": (60.0, 60.0),
            "mane": 26.0, "heat": 0.05, "leak": 0.0, "run": 0.02}
    rest = carried(rest, (-0.62, 0.0, 0.26, 40.0), (-0.56, 0.24, 0.02, 70.0), (0.32, -0.2, 0.26, -30.0), (0.56, 0.2, 0.02, -70.0))
    return play(i, START, [(0, {}), (1, burst), (3, stare), (5, slip), (7, flop), (8, bounce), (11, slide), (13.6, rest), (15, rest)],
                flow=START["flow"] + 2.4 * i / 15,
                puddle=0.0 if i < 2 else min(0.3 + 0.75 * (1 - (1 - (i - 2) / 11) ** 2), 1.0) if i < 13 else 1.0,
                puffs=(puff(i, 0, 8, "back", 0.56, 0.3, 0.6, 50), puff(i, 0.5, 7, "leak", 0.44, 0.5, 0.5, 40),
                       puff(i, 6.4, 13, (0.3, -0.9, 0.3), 0.36, 0.1, 0.5, 60),
                       puff(i, 8.5, 13.6, "near", 0.3, 0.1, 0.4, 70)))


STUFFS = {
    "gold": stuff((250, 192, 70), (100, 56, 8), 1.0, 0.36),
    "mercury": stuff((226, 44, 44), (86, 8, 14), 1.0, 0.0, 0.7, True),
    "tin": stuff((206, 214, 220), (38, 42, 62), 1.0, 0.4),
    "core": stuff((96, 52, 48), (30, 12, 18), 1.0, 0.5),
    "wort": stuff((255, 184, 46), (128, 66, 4), 1.0, 0.0, 0.7, True),
    "shine": stuff((255, 244, 190), (150, 96, 20), 0.8, 0.0, 0.0, True),
    "tap": stuff((255, 214, 104), (104, 60, 8), 1.0, 0.3),
    "snout": stuff((250, 178, 140), (104, 40, 24), 1.0, 0.24),
    "hoof": stuff((104, 98, 122), (22, 18, 32), 1.0, 0.5),
    "lid": stuff((226, 128, 78), (96, 32, 12), 1.0, 0.26),
    "white": stuff((255, 248, 230), (60, 46, 50), 0.8, 0.0, 1.0, True),
    "pupil": stuff((34, 26, 38), (14, 10, 18), 1.0, 0.0, 0.8),
}
FOES = {
    "wort": dict(make=hog, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(78, 20, 26), stuffs=STUFFS, **VIEW),
}
