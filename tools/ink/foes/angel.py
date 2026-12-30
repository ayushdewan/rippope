"""The lime-wood angel, awake before she is done. Down to the waist she is carved, below it she is still the block. One wing is gilded, the
other a sawn slab, and of her face there is only what a carver draws on the wood before the first cut. She has the mallet and the chisel in her own
hands and goes on by herself.

Four things can be exchanged, and each is a function: `angel(BASE, WING, OTHER, FACE, **pose)`. `block` is what she stands on, `gilded` the wing that
strikes, `slab` the one that is only roughed out, and `chalked` the face. Colors are in the stuffs at the end.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from bestiary import UPRIGHT
from clock import at, bent
from kit import TAU, Foe, aim, curve, frames, move, scale, stuff, turn, unit, v
from still import play
from steam import band, facing
from wraith import grid, strand

VIEW = dict(yaw=48, raised=9)
SHEET = facing(**VIEW)
NONE = 1e-4

DEEP, WIDE, TOP, FLOOR = 0.78, 0.84, 2.06, 0.72  # half the block, front to back and side to side, its upper edge, and the floor
WAIST = 2.62
UPPER, FORE = 0.92, 0.9
ROOT = (0.27, 0.27, 3.42)  # of the wings, as the chest sees them; y is out to the side

REST = dict(
    place=(0.0, 0.0, 0.0),  # the block: how far it has moved, x, y, z
    tip=0.0,  # degrees that it stands on its front edge
    spin=0.0,  # degrees about the upright, toward the viewer
    sink=0.0,  # how far the waist has gone down into the skirt
    lean=3.0,  # of the chest, toward the hero
    twist=0.0,  # toward the viewer
    roll=0.0,
    look=20.0,  # the head: toward the viewer, down, and to the side
    nod=12.0,
    tilt=6.0,
    near=(-0.62, -0.42, 2.8),  # the hand with the chisel, as the chest sees it
    chisel=(-68.0, 24.0),  # where its edge points: degrees over level, and from the hero toward her
    far=(-0.42, 0.86, 3.68),  # the hand with the mallet
    mallet=(80.0, 60.0),  # where its head is from the hand: degrees over level, and turned toward the viewer
    tuck=0.0,  # 1: the near elbow is held to her side
    root=(0.0, 0.0, 0.0),  # of the gilded wing, away from its place
    sweep=30.0,  # degrees that the wing points backward; -90 is straight at the hero
    open=0.2,  # 0 folded, 1 spread
    lift=0.0,  # degrees that the whole wing is raised
    ruffle=0.0,  # the feathers fan out
    raw=(0.0, 0.0, 0.0, 0.0),  # the slab: moved back, up, and turned about its root and about the upright
    broken=0.0,  # 0..1: it goes with the block and no longer with her
    chip=0.0,  # 0..1: one chip from the chisel to the floor
    burst=0.0,  # 0..1: many
    eyes=0.0,  # 0..1: cut, and open
    halo=0.0,  # degrees that it hangs to the side
    drop=((0.0, 0.0, 0.0, 0.0, 0.0),) * 2,  # chisel and mallet let go: 0..1, then where they are, x, y, z, and degrees that they are turned over
)


# ---------------------------------------------------------------------------------------------------------------------
# The robe
# ---------------------------------------------------------------------------------------------------------------------
# From the block to the neck: height, half as deep, half as wide, how far forward, how deep the folds are, how much it goes with the chest
FIGURE = [
    (2.02, 0.60, 0.68, 0.00, 0.07, 0.0),
    (2.2, 0.50, 0.58, 0.00, 0.10, 0.15),
    (2.36, 0.40, 0.49, 0.00, 0.09, 0.4),
    (2.52, 0.30, 0.40, 0.00, 0.05, 0.65),
    (WAIST, 0.265, 0.36, 0.00, 0.03, 0.75),
    (2.76, 0.285, 0.375, -0.01, 0.055, 0.9),
    (3.02, 0.335, 0.43, -0.04, 0.045, 1.0),
    (3.24, 0.335, 0.47, -0.04, 0.03, 1.0),
    (3.42, 0.30, 0.50, -0.02, 0.018, 1.0),
    (3.56, 0.255, 0.45, 0.00, 0.01, 1.0),
    (3.66, 0.20, 0.30, 0.00, 0.0, 1.0),
    (3.73, 0.15, 0.17, -0.01, 0.0, 1.0),
]


class Robe:
    """The figure as a surface: `at(z, a, out)` is a point of it at a height and an angle (180 is ahead, 270 the near side), in the creature."""

    def __init__(self, low, high):
        self.low, self.high = low, high
        q = np.array(FIGURE)
        self.z = np.linspace(q[0, 0], q[-1, 0], 200)
        # Rounded between the places, or every one of them would be an edge
        c = curve(np.column_stack([q[:, 0], q[:, 1:]]), 400)
        self.v = np.stack([np.interp(self.z, c[:, 0], c[:, k]) for k in range(1, 6)], 1)

    def at(self, z, a, out=0.0):
        z, a = np.broadcast_arrays(np.asarray(z, float), np.radians(np.asarray(a, float)))
        d, w, ahead, deep, k = (np.interp(z, self.z, self.v[:, n]) for n in range(5))
        # Folds are ridges with sharp valleys; they wander a little, and every other one ends on its way up
        wander = a + 0.1 * np.sin(3 * a + z * 1.7) + 0.05 * np.sin(z * 5)
        fold = np.abs(np.cos(wander * 6.5)) ** 0.6 + 0.45 * np.abs(np.cos(wander * 13 + 0.6)) ** 0.6 * np.clip((2.6 - z) * 1.6, 0, 1)
        r = 1 + deep * (fold * 1.7 - 1.0)
        q = np.stack([ahead + np.cos(a) * (d * r + out), np.sin(a) * (w * r + out), z], -1)
        lay = lambda m: q @ m[:3, :3].T + m[:3, 3]
        return lay(self.low) * (1 - k)[..., None] + lay(self.high) * k[..., None]


def robe(f, body):
    z = np.concatenate([np.linspace(2.02, WAIST, 12), np.linspace(WAIST, 3.73, 20)[1:]])
    a = np.linspace(0, 360, 145)
    zz, aa = np.meshgrid(z, a, indexing="ij")
    grid(f, "lime", body.at(zz, aa), np.radians(a) * 0.45, z[:, None], 0.45)
    # A girdle, and a band around the neck
    for z0, z1, out, mat in ((WAIST - 0.055, WAIST + 0.055, 0.035, "gilt"), (3.655, 3.74, 0.022, "gilt")):
        rows = np.array([(z0, 0.0), (z0, out), ((z0 + z1) / 2, out * 1.35), (z1, out), (z1, 0.0)])
        aa = np.linspace(0, 360, 61)
        grid(f, mat, np.array([body.at(q, aa, o) for q, o in rows]), np.radians(aa) * 0.35, rows[:, :1], 0.35)
    # The stole, crossed on the breast as angels wear it
    for s in (1, -1):
        way = curve(
            [
                (3.62, 180 - s * 84, 0),
                (3.6, 180 - s * 62, 0),
                (3.36, 180 - s * 36, 0),
                (3.06, 180 + s * 2, 0),
                (2.82, 180 + s * 34, 0),
                (2.66, 180 + s * 50, 0),
            ],
            26,
        )
        d = np.gradient(way[:, :2] * (1, math.radians(1) * 0.4), axis=0)
        d /= np.linalg.norm(d, axis=1)[:, None]
        for wide, out, mat in (
            (0.088, 0.03 + 0.012 * (s < 0), "lake"),
            (0.07, 0.042 + 0.012 * (s < 0), "gilt"),
            (0.052, 0.05 + 0.012 * (s < 0), "lake"),
        ):
            u = np.linspace(-1, 1, 7)
            zz = way[:, :1] + d[:, 1:2] * u * wide
            aa = way[:, 1:2] - d[:, :1] * u * wide / (math.radians(1) * 0.4)
            grid(f, mat, body.at(zz, aa, out), way[:, :1], u * wide, 1.0, seam=False)


def sleeve(f, a, elbow, b, ends, mouth, falls):
    """A wide sleeve from the shoulder to `ends` of the way from elbow to wrist, cut like a bell, lined. Its `mouth` is that wide and hangs down."""
    d = unit(b - elbow)
    last = elbow + (b - elbow) * ends
    path = curve([a + unit(a - elbow) * 0.02, a + (elbow - a) * 0.5, elbow, elbow + (last - elbow) * 0.5, last], 34)
    s = np.linspace(0, 1, 34)
    r = np.interp(s, (0, 0.1, 0.35, 0.52, 0.65, 0.85, 1), (0.14, 0.18, 0.165, 0.175, 0.175, 0.17 + 0.3 * (mouth - 0.17), mouth))
    path = path + np.outer(np.clip((s - 0.6) / 0.4, 0, 1) ** 1.5, (0, 0, -falls))
    deep = np.interp(s, (0, 0.15, 0.4, 0.52, 0.7, 1), (0.02, 0.14, 0.24, 0.2, 0.2, 0.17))
    strand(f, "lime", path, r, 0.9, 5, deep, np.interp(s, (0, 0.5, 1), (0, 0.12, 0.2)), 60, fixed=True)
    m = frames(path)[-1]
    x = unit(v(0, 1, 0) - m[:3, 2] * m[1, 2])
    m[:3, 0], m[:3, 1] = x, np.cross(m[:3, 2], x)
    with f.frame(m, scale(1, 0.92, 1)):
        q = mouth
        f.lathe("gilt", [(q - 0.015, -0.06), (q + 0.022, -0.06), (q + 0.03, 0.015), (q - 0.008, 0.015)], 28)
        f.lathe("azure", [(q - 0.006, 0.012), (q * 0.75, -0.1), (0.09, -0.2)], 28, crease=80)
    # The tight sleeve under it, and its cuff
    f.tube("azure", [elbow + d * 0.4, b + d * 0.0], [0.095, 0.08], 16)
    f.tube("gilt", [b - d * 0.04, b + d * 0.02], 0.09, 16)


def fist(f, grip, wrist):
    """A hand closed around something that runs along z of the frame `grip`; `wrist` is where the arm comes from."""
    q = at(np.linalg.inv(grip), *wrist)
    back = math.degrees(math.atan2(q[1], q[0]))
    with f.frame(grip, turn("z", back)):  # x to the wrist
        f.tube("skin", curve([(0.17, 0, 0), (0.11, 0.015, 0), (0.055, 0.03, 0)], 8), [0.075, 0.1, 0.085], 16, flat=0.8, up=(0, 1, 0))
        for k in range(4):
            z = (k - 1.5) * 0.058
            arc = [(0.078 * math.cos(t), 0.078 * math.sin(t), z) for t in np.radians(np.linspace(50, 290, 10))]
            f.tube("skin", arc, [0.032, 0.033, 0.026], 8, up=(0, 0, 1))
        f.tube("skin", curve([(0.12, -0.05, 0.06), (0.06, -0.08, 0.11), (-0.02, -0.075, 0.11)], 8), [0.034, 0.033, 0.025], 8)


# ---------------------------------------------------------------------------------------------------------------------
# Head
# ---------------------------------------------------------------------------------------------------------------------
def planes():
    """A face as it is bosted out: brow, nose and cheeks are planes that meet in edges. Ahead is -x, the middle of the head is the origin."""
    mid = [(0.2, 0.33), (0.325, 0.13), (0.41, -0.08), (0.35, -0.115), (0.34, -0.21), (0.31, -0.38), (0.2, -0.41)]
    side = [
        (0.13, 0.19, 0.3), (0.285, 0.15, 0.1), (0.09, 0.285, 0.05), (0.28, 0.165, -0.1), (0.06, 0.285, -0.12), (0.15, 0.23, -0.26),
        (0.255, 0.125, -0.375),
        (0.325, 0.052, -0.1),  # the nose ends here: a ledge from cheek to cheek is drawn as a moustache
    ]  # fmt: skip
    p = [(-x, 0, z) for x, z in mid] + [(-x, s * y, z) for s in (1, -1) for x, y, z in side]
    n = len(mid)
    one = [(0, 1, 7), (7, 1, 8), (7, 8, 9), (1, 2, 14), (1, 14, 8), (8, 14, 10), (8, 10, 9), (9, 10, 11), (2, 3, 14), (3, 4, 14), (14, 4, 10),
           (10, 4, 13), (10, 13, 12), (10, 12, 11), (4, 5, 13), (5, 6, 13)]  # fmt: skip
    far = lambda i: i if i < n else i + len(side)
    return np.array(p, float), [(a, c, b) for a, b, c in one] + [(far(a), far(b), far(c)) for a, b, c in one]


PLANES = planes()


def on_face(y, z):
    """How far ahead the wood is at a place of the face."""
    p, tri = PLANES
    best = -0.2
    for a, b, c in (p[list(t)] for t in tri):
        m = np.array([b[1:] - a[1:], c[1:] - a[1:]]).T
        if abs(np.linalg.det(m)) > 1e-9:
            u, w = np.linalg.solve(m, np.array([y, z]) - a[1:])
            if u > -1e-6 and w > -1e-6 and u + w < 1 + 1e-6:
                best = min(best, (a + (b - a) * u + (c - a) * w)[0])
    return best


def sketched(f, path, wide, mat="pencil"):
    """A line drawn on the face, through places (y, z)."""
    q = curve([(0, *k) for k in path], 11)
    p = np.array([(on_face(y, z) - 0.006, y, z) for _, y, z in q])
    d = np.gradient(p, axis=0)
    out = np.array([unit(v(-1, 1.2 * y, 0)) for y in p[:, 1]])
    n = np.cross(d, out)
    n *= (wide / 2 * np.minimum(1, 0.35 + 1.4 * np.sin(np.linspace(0, math.pi, 11))) / np.maximum(np.linalg.norm(n, axis=1), 1e-9))[:, None]
    f.add(mat, np.vstack([p + n, p - n]), [t for i in range(10) for t in ((i, i + 1, i + 11), (i + 1, i + 12, i + 11))])


def chalked(f, p):
    """Not yet a face: the planes, in chalk the middle line that a carver measures from, and in pencil two shut eyes, their brows and a mouth."""
    f.add("lime", *PLANES)
    sketched(f, [(0, 0.17), (0, 0.08), (0, -0.05)], 0.012, "chalk")
    sketched(f, [(0, -0.26), (0, -0.31), (0, -0.37)], 0.012, "chalk")
    sketched(f, [(-0.075, -0.232), (-0.035, -0.222), (0, -0.23), (0.035, -0.222), (0.075, -0.232)], 0.018)
    for s in (-1, 1):
        # Lids as if she slept; when a chip has gone there is an eye under them
        sketched(f, [(s * 0.085, 0.0), (s * 0.115, -0.026), (s * 0.15, -0.03), (s * 0.19, -0.01)], 0.024)
        sketched(f, [(s * 0.06, 0.085), (s * 0.12, 0.1), (s * 0.2, 0.07)], 0.013)
        with f.frame(aim((-0.3, s * 0.125, 0.0), (-1, s * 0.22, -0.1), up=(0, 0, 1)), scale(max(p["eyes"], NONE))):  # x is up
            f.ball("paper", (0, 0, 0), (0.044, 0.064, 0.034), 14)
            f.lathe("azure", [(0.032, 0.028), (0.02, 0.038), (0.002, 0.039)], 12)


def tress(f, way, r, folds=3, turns=0.7, late=(0, 0, 0)):
    """A lock of carved hair."""
    c = curve(way, 34)
    s = np.linspace(0, 1, 34)
    c = c + np.outer(s**2, late)
    m = frames(c, up=(1, 0, 0))
    wave = 0.045 * np.sin(s * 17 + way[0][1] * 9) * np.clip(s * 3 - 0.6, 0, 1)
    c = c + np.array([q[:3, 1] for q in m]) * wave[:, None]
    strand(f, "hair", c, np.interp(s, (0, 0.15, 0.6, 0.85, 1), (0.6, 1, 1, 0.75, 0.12)) * r, 0.8, folds, 0.22, s * turns, 24)


def head(f, p, m):
    """`m` is the frame of the head, its middle between the ears."""
    with f.frame(m), f.turning("z", 0):  # it throws no shade: the breast would lie in the dark
        f.ball("hair", (0.05, 0, 0.05), (0.315, 0.31, 0.375), 24)
        f.ball("lime", (-0.03, 0, -0.1), (0.24, 0.23, 0.27), 20)
        p["face"](f, p)
        # Parted in the middle and laid back over the ears
        for s in (-1, 1):
            tress(
                f,
                [
                    (-0.14, s * 0.02, 0.385),
                    (-0.2, s * 0.17, 0.3),
                    (-0.13, s * 0.295, 0.08),
                    (-0.02, s * 0.32, -0.14),
                    (0.05, s * 0.33, -0.38),
                    (0.0, s * 0.37, -0.62),
                    (-0.06, s * 0.4, -0.92),
                ],
                0.1,
            )
            tress(
                f,
                [
                    (-0.02, s * 0.03, 0.425),
                    (-0.05, s * 0.2, 0.34),
                    (0.02, s * 0.33, 0.1),
                    (0.1, s * 0.34, -0.18),
                    (0.14, s * 0.36, -0.5),
                    (0.1, s * 0.42, -0.85),
                ],
                0.12,
            )
            tress(
                f,
                [
                    (0.12, s * 0.03, 0.42),
                    (0.14, s * 0.2, 0.34),
                    (0.19, s * 0.3, 0.08),
                    (0.24, s * 0.27, -0.25),
                    (0.28, s * 0.27, -0.6),
                    (0.26, s * 0.3, -1.05),
                ],
                0.14,
            )
            tress(f, [(0.24, s * 0.04, 0.34), (0.32, s * 0.12, 0.12), (0.33, s * 0.13, -0.2), (0.34, s * 0.12, -0.6), (0.32, s * 0.14, -1.15)], 0.15)
        # A fillet with a stone
        a = np.linspace(0, TAU, 41)
        ring = np.stack([0.03 - 0.375 * np.cos(a), 0.385 * np.sin(a), 0.21 + 0.05 * np.cos(a)], 1)
        f.tube("gilt", ring, 0.03, 8, caps=False)
        f.ball("lake", (-0.36, 0, 0.265), (0.035, 0.055, 0.06), 12)
        halo(f, p["halo"])


def halo(f, slip):
    with f.frame(move(0.3, 0, 0.12), turn("x", slip), turn("y", -90 + abs(slip) * 0.6)):  # its middle behind her, its face ahead
        r = 0.6
        f.lathe("gilt", [(r - 0.12, -0.025), (r, -0.025), (r, 0.025), (r - 0.12, 0.025), (r - 0.12, -0.025)], 48)
        for q in (r - 0.12, r):
            f.ring("gilt", q, 0.02, segs=48, thin=8)
        f.rod("iron", (0.05, 0, -0.03), (r - 0.05, 0, -0.03), 0.02, segs=8)


# ---------------------------------------------------------------------------------------------------------------------
# Wings
# ---------------------------------------------------------------------------------------------------------------------
def hung(root, deg, side):
    """The frame of a wing: x out along it, y up, z ahead. `side` is -1 for the near one."""
    a = math.radians(deg)
    m = np.eye(4)
    m[:3, 0] = math.sin(a), side * math.cos(a), 0
    m[:3, 1] = 0, 0, 1
    m[:3, 2] = np.cross(m[:3, 0], m[:3, 1])
    m[:3, 3] = root
    return m


def blade(long, wide, bow=0.0):
    """The outline of a feather along x, that goes round at its end; `bow` bends it down."""
    x = np.array([0, 0.12, 0.35, 0.6, 0.8, 0.91, 0.975, 1.0])
    y = np.array([0.22, 0.38, 0.5, 0.5, 0.46, 0.36, 0.2, 0.0])
    mid = -bow * x**2
    up = np.stack([x * long, mid * long + y * wide], 1)
    down = np.stack([x * long, mid * long - y * wide], 1)
    return np.vstack([down, up[::-1][1:]])


def feather(f, mat, root, deg, long, wide, t, bow=0.05):
    with f.frame(move(*root, 0), turn("z", deg)):
        f.plate(mat, blade(long, wide, bow), t)
        x = np.linspace(0.3, 0.93, 7)
        for z in (-1, 1):
            with f.frame(move(0, 0, z * (t / 2 + 0.004))):
                drawn(f, "vein", np.stack([x * long, -bow * x**2 * long], 1), 0.024)


def gilded(f, p):
    """The finished wing on its bones: from the root up to the wrist and out to the tip. What lies above is thicker, so it looks the same from both
    sides, and she can show either."""
    o, fan = p["open"], p["ruffle"]
    a, b = math.radians(74 - 60 * o), math.radians(22 - 22 * o)
    s = np.zeros(2)
    w = s + 1.4 * np.array([math.cos(a), math.sin(a)])
    t = w + 0.62 * np.array([math.cos(b), math.sin(b)])
    on = lambda q: s + (w - s) * q if q <= 1 else w + (t - w) * (q - 1)
    # Along the bones, 0 at the root and 2 at the tip: where feathers point and how long they are
    way = lambda q: np.interp(q, (0, 1, 2), (-101 + 4 * o, -90 + 10 * o, -72 + 54 * o)) + fan * (q - 1) * 9
    far = lambda q: np.interp(q, (0, 0.5, 1, 1.5, 2), (0.85, 1.45, 2.05, 2.5, 2.62))
    for k in range(13):
        q = 0.12 + 1.86 * k / 12
        feather(f, "gilt", on(q), way(q), far(q), 0.31, 0.045 + 0.012 * (k % 2))
    for k in range(12):
        q = 0.1 + 1.86 * k / 11
        feather(f, "gilt2", on(q), way(q) + 3, far(q) * 0.5, 0.29, 0.1 + 0.012 * (k % 2))
    for k in range(13):
        q = 0.06 + 1.92 * k / 12
        feather(f, "gilt", on(q), way(q) + 6, 0.2 + far(q) * 0.16, 0.26, 0.155 + 0.012 * (k % 2))
    bones = curve([(*s, 0), (*(s + (w - s) * 0.5 + (-0.05, 0.03)), 0), (*w, 0), (*((w + t) / 2 + (0, 0.03)), 0), (*t, 0)], 24)
    f.tube("gilt", bones, [0.14, 0.13, 0.125, 0.13, 0.1, 0.05], 14, flat=0.95, up=(0, 0, 1))


def drawn(f, mat, path, wide):
    """A stroke in the sheet of the frame, thin at both ends."""
    p = np.array(path, float)
    d = np.gradient(p, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
    n = np.stack([-d[:, 1], d[:, 0]], 1) * (wide * np.minimum(1, 0.25 + 1.6 * np.sin(np.linspace(0, math.pi, len(p)))))[:, None] / 2
    band(f, mat, p + n, p - n, 0.0)


def gouges(f, spots, long=0.2, wide=0.12):
    """Where a gouge has come out of the wood: bows in rows, on the sheet of the frame. `spots` are x, y and degrees."""
    a = np.radians(np.linspace(188, 352, 9))
    bow = np.stack([np.cos(a) * wide / 2, np.sin(a) * long / 2], 1)
    for x, y, deg in spots:
        with f.frame(move(x, y, 0), turn("z", deg)):
            drawn(f, "mark", bow, 0.026)


def scatter(poly, step, seed, lean=0.0):
    """Places in rows inside an outline, a little out of line."""
    rng = np.random.default_rng(seed)
    p = np.array(poly, float)
    out = []
    lo, hi = p.min(0) + step[0] * 0.3, p.max(0)
    for j, y in enumerate(np.arange(lo[1], hi[1], step[1])):
        for x in np.arange(lo[0] + step[0] * 0.5 * (j % 2), hi[0], step[0]):
            q = np.array([x, y]) + rng.uniform(-0.18, 0.18, 2) * step
            inside = False
            for a, b in zip(p, np.roll(p, -1, 0)):
                if (a[1] > q[1]) != (b[1] > q[1]) and q[0] < (b[0] - a[0]) * (q[1] - a[1]) / (b[1] - a[1]) + a[0]:
                    inside = not inside
            edge = min(np.linalg.norm(a + (b - a) * np.clip((q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1) - q) for a, b in zip(p, np.roll(p, -1, 0)))
            if inside and edge > step[1] * 0.42:
                out.append((*q, lean + rng.uniform(-14, 14)))
    return out


SLAB = [
    (0.0, -0.3),
    (0.36, -0.46),
    (0.4, -0.74),
    (0.74, -0.86),
    (0.78, -1.12),
    (1.14, -1.2),
    (1.2, -1.42),
    (1.46, -1.4),
    (1.66, -0.2),
    (1.64, 0.8),
    (1.42, 1.4),
    (1.04, 1.66),
    (0.64, 1.5),
    (0.16, 0.7),
    (-0.08, 0.2),
]


def slab(f, p):
    """The other wing: sawn out of a plank and gone over with the gouge, the feathers only drawn on it."""
    f.plate("raw", SLAB, 0.24)
    with f.frame(move(0, 0, -0.126)):
        gouges(f, scatter(SLAB, (0.2, 0.25), 3, -8), 0.26, 0.16)
        for path in ([(0.06, 0.55), (0.45, 0.8), (0.9, 0.92), (1.36, 0.86)], [(0.06, 0.02), (0.55, 0.16), (1.0, 0.2), (1.44, 0.12)]):
            for k, (a, b) in enumerate(zip(path, path[1:])):  # each row of feathers is a garland
                m = (np.array(a) + b) / 2
                drawn(f, "chalk", curve([a, m - (0, 0.17), b], 10), 0.034)
        for x in (0.42, 0.72, 1.02, 1.28):
            drawn(f, "chalk", curve([(x - 0.08, 0.08), (x + 0.02, -0.4), (x - 0.06, -0.3 - 0.62 * x)], 12), 0.034)


# ---------------------------------------------------------------------------------------------------------------------
# The block
# ---------------------------------------------------------------------------------------------------------------------
def block(f, p):
    """The rest of the lime tree: sawn below, cut in facets where she begins, and at one corner there is still bark."""
    f.block("raw", (2 * DEEP, 2 * WIDE, TOP - FLOOR), (0, 0, (TOP + FLOOR) / 2), 0.03)
    # The first rough cuts around her, eight planes that meet in edges
    a = np.radians(np.arange(8) * 45 + 22.5)
    rows = []
    for z, d, w, sq in ((TOP - 0.02, 0.78, 0.84, 1.1), (TOP + 0.1, 0.72, 0.8, 1.05), (TOP + 0.2, 0.5, 0.58, 1.0)):
        rows.append(np.stack([np.cos(a) * d * sq, np.sin(a) * w * sq, np.full(8, z) + 0.03 * np.sin(np.arange(8) * 2.4)], 1))
    pts = np.vstack(rows)
    tri = [
        t
        for i in range(2)
        for j in range(8)
        for t in ((i * 8 + j, i * 8 + (j + 1) % 8, (i + 1) * 8 + j), (i * 8 + (j + 1) % 8, (i + 1) * 8 + (j + 1) % 8, (i + 1) * 8 + j))
    ]
    f.add("raw2", pts, tri)
    # Gouge marks in rows on the two sides that are seen, fewer toward the floor
    with f.frame(move(-DEEP - 0.004, 0, 0), turn("z", -90), UPRIGHT):
        gouges(f, scatter([(-WIDE + 0.04, 1.55), (WIDE - 0.5, 1.72), (WIDE - 0.04, TOP - 0.02), (-WIDE + 0.04, TOP - 0.02)], (0.15, 0.17), 5))
    with f.frame(move(0, -WIDE - 0.004, 0), UPRIGHT):
        gouges(f, scatter([(-DEEP + 0.04, 1.72), (DEEP - 0.25, 1.4), (DEEP - 0.04, TOP - 0.02), (-DEEP + 0.04, TOP - 0.02)], (0.15, 0.17), 6))
    # Bark on the corner to the right
    edge = [(DEEP - 0.2, -WIDE - 0.03), (DEEP + 0.03, -WIDE - 0.03), (DEEP + 0.03, -WIDE + 0.2)]
    for k, (z0, z1) in enumerate(((0.0, 0.36), (0.38, 0.68), (0.7, 1.02))):
        f.plate("bark", [(x + 0.03 * math.sin(k * 2 + j), y) for j, (x, y) in enumerate(edge)], z1 - z0, FLOOR + (z0 + z1) / 2)
    # On both sides the rest of the robe is drawn, down to the hem and the tips of her shoes
    q = FLOOR + 0.2
    with f.frame(move(-DEEP - 0.01, 0, 0), turn("z", -90), UPRIGHT):
        for x0, x1, x2 in (
            (-0.62, -0.7, -0.76),
            (-0.36, -0.34, -0.46),
            (-0.1, -0.16, -0.12),
            (0.16, 0.1, 0.2),
            (0.4, 0.46, 0.44),
            (0.62, 0.68, 0.76),
        ):
            drawn(f, "chalk", curve([(x0, TOP - 0.06), (x1, (TOP + q) / 2 + 0.1), (x2, q + 0.03)], 12), 0.03)
        drawn(
            f,
            "chalk",
            curve([(-0.78, q + 0.04), (-0.5, q - 0.03), (-0.2, q + 0.03), (0.12, q - 0.03), (0.45, q + 0.03), (0.78, q - 0.02)], 26),
            0.034,
        )
        for x in (-0.24, 0.2):
            drawn(f, "chalk", curve([(x - 0.13, q - 0.02), (x - 0.06, q - 0.12), (x + 0.06, q - 0.12), (x + 0.13, q - 0.02)], 12), 0.03)
    with f.frame(move(0, -WIDE - 0.01, 0), UPRIGHT):
        for x0, x1, x2 in ((-0.6, -0.66, -0.7), (-0.32, -0.28, -0.4), (-0.02, -0.1, -0.04), (0.28, 0.24, 0.34)):
            drawn(f, "chalk", curve([(x0, TOP - 0.06), (x1, (TOP + q) / 2 + 0.1), (x2, q + 0.03)], 12), 0.03)
        drawn(f, "chalk", curve([(-0.74, q - 0.02), (-0.42, q + 0.03), (-0.1, q - 0.03), (0.2, q + 0.02), (0.5, q - 0.02)], 20), 0.034)


# ---------------------------------------------------------------------------------------------------------------------
# Tools and chips
# ---------------------------------------------------------------------------------------------------------------------
def gouge(f):
    """Its edge toward +z, the hand at the origin."""
    f.lathe("boxwood", [(0.02, -0.3), (0.075, -0.3), (0.085, -0.25), (0.06, -0.12), (0.055, 0.05), (0.07, 0.16), (0.045, 0.2), (0.02, 0.2)], 16)
    f.lathe("brass", [(0.02, 0.17), (0.058, 0.17), (0.05, 0.24), (0.02, 0.24)], 14)
    f.beam("steel", (0, 0, 0.22), (0, 0, 0.62), 0.09, 0.035, bevel=0.01)


def mallet(f):
    """The hand at the origin and the head up along z; it strikes with the side at -x."""
    f.lathe("boxwood", [(0.02, -0.14), (0.05, -0.14), (0.058, -0.08), (0.045, 0.1), (0.05, 0.5), (0.02, 0.5)], 14)
    f.block("mahogany", (0.62, 0.3, 0.34), (0, 0, 0.46), 0.045)
    for x in (-0.24, 0.24):
        f.block("iron", (0.05, 0.315, 0.355), (x, 0, 0.46), 0.03)


def shaving(f, mat="cut", s=1.0):
    p = curve([(-0.11 * s, 0, 0.05 * s), (-0.03 * s, 0, -0.01), (0.06 * s, 0, 0.0), (0.12 * s, 0, 0.07 * s)], 8)
    f.ribbon(mat, p, [0.05 * s, 0.1 * s, 0.1 * s, 0.06 * s], 0.02)


LYING = [
    (-1.3, -0.5, 1.0, 20),
    (-1.12, 0.4, 0.8, 100),
    (-0.75, -1.3, 1.1, 60),
    (0.1, -1.24, 0.8, 150),
    (-1.5, -0.05, 0.7, 200),
    (0.62, -1.42, 0.9, 10),
]


def chips(f, p, edge, hide):
    for x, y, s, deg in LYING:
        with f.frame(move(x, y, FLOOR + 0.03), turn("z", deg)):
            shaving(f, "cut", s)
    # One that comes off the chisel, flies a little way out and is on the floor
    t = p["chip"]
    there = 0 < t < 1
    q = edge + v(-0.75 * t, -0.35 * t, 0) if there else hide
    q = v(q[0], q[1], max(FLOOR + 0.04, edge[2] + 0.5 * t - 3.4 * t * t)) if there else q
    with f.frame(move(*q), turn("y", 500 * t), turn("z", 60), scale(min(1, t * 9, (1 - t) * 8) if there else NONE)):
        shaving(f, "cut", 1.15)
    t = p["burst"]
    there = 0 < t < 1
    rng = np.random.default_rng(4)
    for k in range(14):
        a, up, far, s, deg = rng.uniform(100, 280), rng.uniform(0.6, 2.4), rng.uniform(0.7, 2.0), rng.uniform(0.8, 1.7), rng.uniform(0, 360)
        g = v(math.cos(math.radians(a)), math.sin(math.radians(a)), 0)
        q = v(-0.3, -0.3, 3.7 - 0.09 * k) + g * (0.25 + far * t) + v(0, 0, up * t - 3.0 * t * t)
        q[2] = max(q[2], FLOOR + 0.12)
        with f.frame(
            move(*(q if there else hide)), turn("z", deg), turn("y", 700 * t + deg), scale(s * min(1, t * 8, (1 - t) * 4) if there else NONE)
        ):
            shaving(f, "cut", 1.5)


# ---------------------------------------------------------------------------------------------------------------------
# All of her
# ---------------------------------------------------------------------------------------------------------------------
def way(up, off):
    """A direction: 0 is toward the hero, `up` degrees over level, and `off` degrees from there toward the viewer."""
    a, b = math.radians(up), math.radians(off)
    return v(-math.cos(a) * math.cos(b), -math.cos(a) * math.sin(b), math.sin(a))


def angel(base, wing, other, face, **pose):
    p = {**REST, **pose, "face": face}
    f = Foe()
    x, y, z = p["place"]
    edge = -DEEP if p["tip"] > 0 else DEEP
    low = move(x, y, z) @ turn("z", p["spin"]) @ move(edge, 0, FLOOR) @ turn("y", -p["tip"]) @ move(-edge, 0, -FLOOR)
    chest = low @ move(0, 0, WAIST - p["sink"]) @ turn("z", p["twist"]) @ turn("y", -p["lean"]) @ turn("x", p["roll"]) @ move(0, 0, -WAIST)
    with f.frame(low):
        base(f, p)
    # Wings first: they are behind her
    rx, ry, rz = ROOT
    dx, dz, deg, spun = p["raw"]
    q = p["broken"]
    with f.frame(chest * (1 - q) + low * q, move(dx, 0, dz), hung((rx, ry, rz), spun - 22, 1), turn("z", deg - 12)), f.named("slab"):
        other(f, p)
    dx, dy, dz = p["root"]
    # Gold has to shine on both sides. From the front it has the light of its place at rest; when it has swung past the viewer and shows the back,
    # that of a wing which hangs there turned round
    past = p["sweep"] < -(VIEW["yaw"] + p["spin"] + p["twist"])
    lamp = move(0, 0, 60 * past) @ turn("z", (-138 if past else REST["sweep"]) - p["sweep"])
    with (
        f.frame(chest, move(rx + dx, -ry + dy, rz + dz)),
        f.turning("z", p["sweep"], lamp),
        f.frame(hung((0, 0, 0), 0, -1), turn("z", p["lift"])),
        f.named("wing"),
    ):
        wing(f, p)
    body = Robe(low, chest)
    with f.named("figure"):
        robe(f, body)
        neck = chest @ move(-0.01, 0, 3.7)
        f.tube("lime", [at(neck, 0.02, 0, -0.1), at(neck, -0.02, 0, 0.12), at(neck, -0.05, 0, 0.32)], [0.15, 0.115, 0.125], 18)
    with f.named("head"):
        head(
            f, p, neck @ move(-0.03, 0, 0.14) @ turn("z", p["look"]) @ turn("y", -p["nod"]) @ turn("x", p["tilt"]) @ move(-0.05, 0, 0.4) @ scale(1.06)
        )
    # The far arm with the mallet, then the near one with the chisel
    for k, (side, hand, tool) in enumerate(((1, "far", mallet), (-1, "near", gouge))):
        a, b = at(chest, 0.0, side * 0.44, 3.46), at(chest, *p[hand])
        elbow, b = bent(a, b, UPPER, FORE, chest[:3, :3] @ v(0.35, side * 0.9 * (1 - 0.9 * p["tuck"] * k), -0.75))
        with f.named(("armf", "armn")[k]):
            sleeve(f, a, elbow, b, *((0.52, 0.21, 0.02), (0.8, 0.3, 0.17))[k])
        if k:
            d = chest[:3, :3] @ way(*p["chisel"])
            grip = aim(b, d, up=chest[:3, :3] @ v(0, 0, 1))
        else:
            up, off = p["mallet"]
            grip = aim(b, chest[:3, :3] @ way(up, off), up=chest[:3, :3] @ way(up - 90, off))
        wrist = b - unit(b - elbow) * 0.12
        with f.named(("handf", "handn")[k]):
            fist(f, grip, wrist)
        off, x, y, z, deg = p["drop"][1 - k]
        if off > 0:
            grip = move(*(b * (1 - off) + v(x, y, z) * off)) @ turn("z", 146 - 176 * k) @ turn("y", deg)
        with f.frame(grip), f.named(("mallet", "chisel")[k]):
            tool(f)
            if k:
                edge = at(f.at, 0, 0, 0.6)
    chips(f, p, edge, at(low, 0, 0, 0.8))
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How she moves
# ---------------------------------------------------------------------------------------------------------------------
TAP = dict(far=(-0.36, 0.12, 3.22), mallet=(12.0, 75.0))  # the mallet on the end of the chisel


def idle(i):
    """One tap at her own side, and a chip falls."""
    lift = dict(far=(-0.38, 0.88, 3.74), mallet=(88.0, 60.0), nod=11.0)
    bounce = dict(far=(-0.38, 0.24, 3.36), mallet=(24.0, 72.0), nod=13.0)
    late = i - 12
    return {
        **play(i, REST, [(0, {}), (7, lift), (9, lift), (12, {**TAP, "nod": 13.5}), (13, bounce), (19, {}), (24, {})]),
        "ruffle": 0.35 * math.sin(late * 1.5) * math.exp(-late / 3) if late > 0 else 0.0,
        "chip": max(0.0, late / 11.6),
    }


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    """Frame `i` on the way through `poses`, each a frame number and what differs then from the start."""
    return {**START, **play(i, START, poses, **fixed)}


def hit(i):
    """Chips fly, and for a moment there is a little more of her face: her eyes are open."""
    back = dict(
        tip=-7.0,
        lean=-12.0,
        twist=8.0,
        nod=-12.0,
        tilt=-8.0,
        look=26.0,
        far=(-0.2, 1.0, 3.95),
        mallet=(110.0, 60.0),
        near=(-0.8, -0.5, 3.0),
        sweep=66.0,
        open=0.2,
        lift=10.0,
        ruffle=0.4,
        raw=(0.06, 0.0, -9.0, 8.0),
        halo=-8.0,
        eyes=1.0,
    )
    over = {
        **back,
        "tip": -3.0,
        "lean": -4.0,
        "nod": 4.0,
        "look": 34.0,
        "open": 0.2,
        "sweep": 44.0,
        "lift": 0.0,
        "ruffle": 0.0,
        "halo": 5.0,
        "raw": (0.0, 0.0, 3.0, 0.0),
    }
    fore = dict(tip=0.0, lean=6.0, nod=16.0, look=26.0, open=0.15, ruffle=-0.2, eyes=1.0, halo=-2.0)
    return act(i, [(0, {}), (1, back), (3, over), (5, fore), (6, dict(eyes=0.0)), (7, {})], burst=(0, 0.12, 0.28, 0.44, 0.6, 0.76, 0.92, 0)[i])


def strike(i):
    """She turns away on her block, and the gilded wing comes round like a door, with all of her behind it."""
    turned = dict(
        spin=6.0,
        twist=20.0,
        lean=0.0,
        look=4.0,
        nod=8.0,
        sweep=26.0,
        open=0.12,
        lift=8.0,
        far=(-0.5, 0.7, 3.4),
        mallet=(60.0, 40.0),
        near=(-0.5, -0.5, 2.95),
        tip=-1.0,
    )
    wound = {
        **turned,
        "spin": 12.0,
        "twist": 34.0,
        "lean": -6.0,
        "look": -14.0,
        "sweep": 20.0,
        "open": 0.12,
        "lift": 14.0,
        "tip": -5.0,
        "ruffle": 0.4,
    }
    swing = dict(
        spin=2.0,
        twist=0.0,
        lean=4.0,
        look=24.0,
        sweep=-16.0,
        open=0.7,
        lift=4.0,
        root=(-0.1, -0.2, 0.0),
        far=(0.1, 1.0, 3.3),
        mallet=(50.0, 120.0),
        near=(-0.8, -0.2, 3.0),
        tuck=0.6,
        tip=4.0,
        place=(-0.1, 0.0, 0.0),
        ruffle=-0.6,
    )
    blow = dict(
        spin=-10.0,
        twist=-22.0,
        lean=12.0,
        look=50.0,
        nod=2.0,
        sweep=-65.0,
        open=0.73,
        lift=-6.0,
        root=(-0.25, -0.34, 0.0),
        far=(0.35, 1.0, 3.1),
        mallet=(20.0, 150.0),
        near=(-0.95, -0.1, 3.0),
        tuck=1.0,
        tip=9.0,
        place=(-0.3, 0.0, 0.0),
        ruffle=0.5,
    )
    after = {**blow, "twist": -30.0, "look": 54.0, "sweep": -98.0, "open": 0.3, "lift": -16.0, "tip": 5.0, "ruffle": 1.2, "lean": 14.0}
    back = dict(
        spin=-6.0,
        twist=-8.0,
        lean=5.0,
        look=30.0,
        sweep=-24.0,
        open=0.3,
        root=(-0.1, -0.2, 0.0),
        far=(-0.1, 1.0, 3.5),
        mallet=(70.0, 90.0),
        ruffle=0.0,
        place=(-0.1, 0.0, 0.0),
    )
    return act(i, [(0, {}), (3, turned), (5, wound), (6, swing), (7, blow), (8, after), (9, after), (11, back), (13, {})])


def fall(i):
    """The tools slip from her hands and the raw wing breaks off. She bows down over the block, folds the other wing over herself, and is a figure
    again."""
    stiff = dict(
        lean=-8.0, nod=-8.0, look=26.0, far=(-0.3, 1.0, 3.8), near=(-0.75, -0.5, 2.95), open=0.12, sweep=60.0, lift=9.0, ruffle=0.2, tip=-3.0
    )
    limp = dict(lean=10.0, nod=20.0, look=22.0, far=(-0.6, 0.6, 2.9), near=(-0.66, -0.4, 2.8), open=0.12, sweep=20.0, sink=0.06, halo=8.0)
    bow = dict(
        lean=34.0,
        nod=30.0,
        look=20.0,
        tilt=10.0,
        far=(-0.62, 0.05, 2.95),
        near=(-0.64, -0.1, 2.9),
        open=0.3,
        sweep=-30.0,
        root=(-0.1, -0.25, 0.0),
        sink=0.16,
        halo=16.0,
    )
    fold = {
        **bow,
        "lean": 36.0,
        "nod": 14.0,
        "tuck": 1.0,
        "open": 0.3,
        "sweep": -92.0,
        "lift": -2.0,
        "root": (-0.05, -0.32, 0.32),
        "sink": 0.24,
        "halo": 26.0,
        "ruffle": 0.6,
    }
    end = {**fold, "lean": 38.0, "nod": 16.0, "sweep": -100.0, "open": 0.22, "lift": -24.0, "ruffle": -0.3, "halo": 24.0}
    t = lambda a, b: float(np.clip((i - a) / (b - a), 0, 1))
    hop = lambda k: (0.0, 1.0, 0.0)[i - k] if k <= i <= k + 2 else 0.0  # things jump once where they land
    m, c, s = t(2, 6), t(4, 8), t(2, 8)
    return act(
        i,
        [(0, {}), (1, stiff), (2, stiff), (5, limp), (8, bow), (11, fold), (13, end), (15, end)],
        drop=(
            (min(1.0, c * 4), -1.15, -0.55, 2.6 - (2.52 - FLOOR) * c**2 + 0.12 * hop(8), 90.0 + 180 * (1 - c)),
            (min(1.0, m * 4), -1.35, 0.75, 2.9 - (2.7 - FLOOR) * m**2 + 0.16 * hop(6), 90.0 + 270 * (1 - m)),
        ),
        raw=(0.12 * s, -0.9 * s**2 + 0.08 * hop(8), -62.0 * s**1.5 + 5.0 * hop(8), 0.0),
        broken=t(2, 4),
    )


STUFFS = dict(
    lime=stuff((255, 230, 178), (98, 60, 28), 0.95, 0.4),
    skin=stuff((255, 226, 184), (98, 56, 34), 0.95, 0.25),
    raw=stuff((236, 196, 132), (88, 50, 20), 1.0, 0.55),
    raw2=stuff((244, 208, 146), (88, 50, 20), 1.0, 0.4),
    cut=stuff((255, 238, 194), (110, 66, 28), 0.9, 0.1, 0.7),
    bark=stuff((132, 82, 58), (44, 20, 14), 1.0, 0.6),
    hair=stuff((228, 158, 78), (86, 42, 10), 1.0, 0.4),
    gilt2=stuff((246, 184, 54), (100, 50, 4), 1.0, 0.36),
    vein=stuff((150, 88, 10), (110, 60, 4), 1.0, 0.0, 0.0),
    chalk=stuff((64, 104, 176), (40, 70, 130), 1.0, 0.0, 0.0),
    mark=stuff((150, 96, 50), (110, 66, 28), 1.0, 0.0, 0.0),
    pencil=stuff((92, 74, 84), (62, 48, 56), 1.0, 0.0, 0.0),
    shadow=stuff((92, 54, 48), (30, 14, 14), 1.0, 0.6),
    azure=stuff((58, 104, 176), (12, 24, 60), 1.0, 0.2),
)

FOES = {
    "angel": dict(
        make=functools.partial(angel, block, gilded, slab, chalked),
        clips=dict(idle=idle, hit=hit, strike=strike, fall=fall),
        room=(136, 14, 14),
        stuffs=STUFFS,
        **VIEW,
    ),
}
