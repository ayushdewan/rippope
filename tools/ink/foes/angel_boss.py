"""The Finished Angel: the one of lime wood, met half done in the gallery, has gone on by herself and is carved to the end. Nothing is left of the
block but the board under her shoes. She has both wings, both gilded, colors on her robe, and a face at last. She kept the tools, for there is always
more to do: the chisel is set on whoever stands before her, and the mallet comes down on it.
"""

from __future__ import annotations

import math

import numpy as np

import angel
from angel import FORE, UPPER, WAIST, Robe, drawn, fist, gilded, hung, sleeve, tress, way
from clock import at, bent
from kit import TAU, Foe, aim, curve, keys, move, scale, stuff, turn, unit, v
from steam import facing
from still import play
from wraith import grid

VIEW = dict(yaw=42, raised=9)
SHEET = facing(**VIEW)
NONE = 1e-4
HEAD = 1.36  # how much larger her head is than the angel's, and the halo with it
HEM, FLOOR = -0.42, -0.72
ROOT = (0.24, 0.24, 3.4)

REST = dict(
    place=(0.0, 0.0, 0.0),
    tilt=0.0,  # all of her toward the hero, about her feet
    spin=0.0,
    sink=0.0,  # how far she has gone down on her knees
    trail=(0.0, 0.0),  # the hem: how far it stays behind, and to the side
    flare=0.0,
    lean=2.0,
    twist=0.0,
    roll=0.0,
    look=24.0,
    nod=4.0,
    cock=5.0,  # the head to the side
    near=(-0.78, -0.4, 2.72),
    chisel=(-56.0, -4.0),
    far=(-0.4, 0.98, 3.42),
    mallet=(74.0, 20.0),
    tuck=0.0,
    # The wings: degrees backward, degrees raised, how far they are spread, and how the feathers fan out
    wing=(38.0, 32.0, 0.4, 0.0),
    wing2=(-24.0, 35.0, 0.4, 0.0),
    shift=(0.0, 0.0, 0.0),  # of the near one from its place
    lids=0.22,
    brow=0.0,  # degrees, up in the middle
    gape=0.0,
    smile=0.35,
    slip=0.0,  # degrees that the halo hangs to the side
    lost=(0.0, 0.0, 0.0, 0.0, 0.0),  # 0..1 it is off, then where it is, x, y, z, and degrees that it has rolled
    rays=0.0,  # 0..1: on to the next ray but one
    plume=0.0,  # 0..1: a feather on its way down
    moult=0.0,  # 0..1: many
    burst=0.0,  # 0..1: gold and paint fly off her
    spark=0.0,  # 0..1: the blow at the edge of the chisel
    drop=((0.0, 0.0, 0.0, 0.0, 0.0),) * 2,  # chisel and mallet let go, as with the angel
    lie=(118.0, -42.0),
)


# ---------------------------------------------------------------------------------------------------------------------
# The robe
# ---------------------------------------------------------------------------------------------------------------------
GOWN = [
    (HEM, 0.86, 0.94, 0.03, 0.10, 0.0),
    (0.0, 0.74, 0.82, 0.03, 0.11, 0.0),
    (0.6, 0.62, 0.71, 0.02, 0.10, 0.0),
    (1.2, 0.53, 0.63, 0.01, 0.09, 0.0),
    (1.8, 0.47, 0.57, 0.00, 0.08, 0.1),
    (2.2, 0.39, 0.49, 0.00, 0.06, 0.4),
    (2.45, 0.3, 0.4, 0.00, 0.045, 0.65),
    (WAIST, 0.265, 0.355, 0.00, 0.03, 0.75),
    (2.76, 0.285, 0.375, -0.01, 0.055, 0.9),
    (3.02, 0.335, 0.43, -0.04, 0.045, 1.0),
    (3.24, 0.335, 0.47, -0.04, 0.03, 1.0),
    (3.42, 0.30, 0.50, -0.02, 0.018, 1.0),
    (3.56, 0.255, 0.45, 0.00, 0.01, 1.0),
    (3.66, 0.20, 0.30, 0.00, 0.0, 1.0),
    (3.73, 0.15, 0.17, -0.01, 0.0, 1.0),
]


class Gown(Robe):
    """The robe down to the hem. When she kneels it gets as much wider as it gets shorter, and the hem comes after her when she moves."""

    def __init__(self, low, high, p):
        super().__init__(low, high, GOWN)
        self.p = p

    def at(self, z, a, out=0.0):
        z, a = np.broadcast_arrays(np.asarray(z, float), np.asarray(a, float))
        sink = self.p["sink"]
        t = np.clip((WAIST - z) / (WAIST - HEM), 0, 1)
        q = super().at(z, a, out) @ self.low[:3, :3] - self.low[:3, 3] @ self.low[:3, :3]  # as her feet see it
        # What hangs under the waist stands between it and the floor
        k = np.interp(z, self.z, self.v[:, 4])
        q[..., 2] = q[..., 2] - (1 - k) * sink * (1 - t)
        wide = 1 + sink * 0.42 * np.sin(np.pi * np.clip(t, 0, 1) ** 0.6) * (z < WAIST) + self.p["flare"] * t**2
        s = t**1.6
        q[..., 0] = q[..., 0] * wide + self.p["trail"][0] * s - 0.24 * sink * np.sin(np.pi * t)
        q[..., 1] = q[..., 1] * wide + self.p["trail"][1] * s
        return q @ self.low[:3, :3].T + self.low[:3, 3]


def belt(f, body, mat, rows, a=(0, 360)):
    """A strip around her; `rows` are height and how far out."""
    aa = np.linspace(*a, 121)
    rows = np.array(rows, float)
    grid(f, mat, np.array([body.at(q, aa, o) for q, o in rows]), np.radians(aa) * 0.4, rows[:, :1], 0.4, seam=a == (0, 360))


def dressed(f, body):
    """White linen with a gold hem, over it a blue cloak that is wound about her hips, and the red stole."""
    z = np.concatenate([np.linspace(HEM, 2.2, 26), np.linspace(2.2, WAIST, 7)[1:], np.linspace(WAIST, 3.73, 20)[1:]])
    a = np.linspace(0, 360, 145)
    zz, aa = np.meshgrid(z, a, indexing="ij")
    foot = 0.95 - 0.75 * np.cos(np.radians(a - 105)) + 0.06 * np.sin(np.radians(a * 5))  # of the cloak, which the linen gives way to
    under = np.clip((zz - foot - 0.04) * 8, 0, 1) * np.clip((WAIST - 0.03 - zz) * 8, 0, 1)
    grid(f, "linen", body.at(zz, aa, -0.07 * under), np.radians(a) * 0.55, z[:, None], 0.5)
    for z0, z1, out in ((HEM + 0.02, HEM + 0.13, 0.035), (HEM + 0.2, HEM + 0.24, 0.03)):
        belt(f, body, "gilt", [(z0, 0.0), (z0, out), ((z0 + z1) / 2, out * 1.2), (z1, out), (z1, 0.0)])
    # The cloak: its lower edge rises toward the near side, where the end is tucked into the girdle
    u = np.linspace(0, 1, 15)
    rows = np.array([body.at(foot + (WAIST - foot) * t, a, 0.07 + 0.035 * math.sin(math.pi * t)) for t in u])
    grid(f, "azure", rows, np.radians(a) * 0.5, (u * 1.6)[:, None], 0.5)
    edge = np.array([body.at(foot + q, a, o) for q, o in ((-0.02, 0.03), (-0.03, 0.075), (0.05, 0.085), (0.12, 0.08), (0.12, 0.05))])
    grid(f, "gilt", edge, np.radians(a) * 0.5, np.array([[0.0], [0.04], [0.09], [0.15], [0.17]]), 0.5)
    for k in range(18):  # gold stars on the blue
        b, t = 24 + 40 * (k % 9) + 20 * (k // 9), 0.32 + 0.3 * (k // 9)
        low = float(np.interp(b, a, foot))
        q, n = body.at(low + (WAIST - low) * t, b, 0.1), unit(body.at(1.4, b, 0.4) - body.at(1.4, b, 0.0))
        with f.frame(aim(q, n), scale(0.09)):
            f.plate("gilt", stars(5, 0.45), 0.2)
    for z0, z1, out in ((WAIST - 0.07, WAIST + 0.07, 0.05), (3.64, 3.75, 0.03)):
        belt(f, body, "gilt", [(z0, 0.0), (z0, out), ((z0 + z1) / 2, out * 1.35), (z1, out), (z1, 0.0)])
    for s in (1, -1):
        path = curve(
            [
                (3.62, 180 - s * 84, 0),
                (3.6, 180 - s * 62, 0),
                (3.36, 180 - s * 36, 0),
                (3.06, 180 + s * 2, 0),
                (2.82, 180 + s * 34, 0),
                (2.68, 180 + s * 50, 0),
            ],
            26,
        )
        d = np.gradient(path[:, :2] * (1, math.radians(1) * 0.4), axis=0)
        d /= np.linalg.norm(d, axis=1)[:, None]
        u = np.linspace(-1, 1, 7)
        for wide, out, mat in ((0.095, 0.03, "gilt"), (0.07, 0.044, "lake")):
            zz = path[:, :1] + d[:, 1:2] * u * wide
            aa = path[:, 1:2] - d[:, :1] * u * wide / (math.radians(1) * 0.4)
            grid(f, mat, body.at(zz, aa, out + 0.012 * (s < 0)), path[:, :1], u * wide, 1.0, seam=False)
    q, n = body.at(3.08, 180, 0.07), unit(body.at(3.08, 180, 0.3) - body.at(3.08, 180, 0.0))
    with f.frame(aim(q, n)):
        f.lathe("gilt", [(0.13, -0.02), (0.13, 0.02), (0.09, 0.045), (0.02, 0.045)], 20)
        f.ball("lip", (0, 0, 0.05), (0.07, 0.07, 0.045), 14)


def stars(n, deep):
    a = np.radians(np.arange(2 * n) * 180 / n + 90)
    r = np.where(np.arange(2 * n) % 2, deep, 1.0)
    return np.stack([np.cos(a) * r, np.sin(a) * r], 1)


# ---------------------------------------------------------------------------------------------------------------------
# The face
# ---------------------------------------------------------------------------------------------------------------------
def carved(y, z):
    """How far ahead of the middle of the head the face is at a place of it."""
    bump = lambda y0, z0, wy, wz: np.exp(-(((y - y0) / wy) ** 2) - ((z - z0) / wz) ** 2)
    egg = np.sqrt(np.maximum(1 - (y / 0.315) ** 2 - ((z + 0.02) / 0.46) ** 2, 0.0))
    x = 0.375 * egg**0.85
    x = x + 0.115 * np.exp(-((y / 0.042) ** 2)) * np.clip((0.12 - z) / 0.24, 0, 1) * np.clip((z + 0.165) / 0.035, 0, 1)
    x = x - 0.035 * (bump(0.125, 0.0, 0.075, 0.06) + bump(-0.125, 0.0, 0.075, 0.06))
    return (
        x
        + 0.03 * bump(0, -0.235, 0.085, 0.05)
        + 0.03 * bump(0, -0.385, 0.08, 0.06)
        + 0.012 * (bump(0.17, -0.13, 0.08, 0.08) + bump(-0.17, -0.13, 0.08, 0.08))
    )


def laid(f, mat, y, z, lift):
    """A thin piece on the face, given as rows of places."""
    y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float))
    grid(f, mat, np.stack([-carved(y, z) - lift, y, z], -1), y, z, 1.0, seam=False)


def visage(f, p):
    """Carved, painted, and awake: her eyes are blue."""
    a = np.linspace(0, TAU, 49)
    r = np.linspace(0.0, 1, 22)[:, None] ** 0.8
    y, z = r * np.cos(a) * 0.312, r * np.sin(a) * 0.45 - 0.02
    grid(f, "skin", np.stack([-carved(y, z), y, z], -1), r * 0.4, a * 0.25, 0.4)
    ring = np.linspace(0.02, 1, 6)[:, None]
    for s in (-1, 1):
        laid(f, "blush", s * 0.2 + 0.062 * ring * np.cos(a), -0.135 + 0.042 * ring * np.sin(a), 0.006)
        # An almond; the lid comes down over it and carries the lashes
        cy, cz, w, h = s * 0.13, 0.0, 0.098, 0.072
        u = np.linspace(-1, 1, 21)
        up = cz + h * (1 - np.abs(u) ** 2.2) + 0.012 * u  # the outer corner is a little higher
        low = cz - h * 0.8 * (1 - u * u) + 0.012 * u
        yy = cy + s * u * w
        t = np.linspace(0, 1, 6)[:, None]
        laid(f, "eye", yy, low + (up - low) * t, 0.012)
        rim = np.linspace(0.02, 1, 5)[:, None]
        for mat, size, lift in (("iris", 0.054, 0.018), ("ink", 0.029, 0.023)):
            laid(
                f,
                mat,
                cy - 0.004 + size * rim * np.cos(a),
                np.clip(cz + 0.004 + size * rim * np.sin(a), np.interp(cy, yy[::s], low[::s]), None),
                lift,
            )
        laid(f, "eye", cy - 0.02 + 0.012 * rim * np.cos(a), cz + 0.024 + 0.012 * rim * np.sin(a), 0.027)
        shut = up + (low - up) * p["lids"]
        laid(f, "skin", yy * 1.0, shut + (up + 0.016 - shut) * t, 0.032)
        line = np.stack([-carved(yy, shut) - 0.036, yy, shut], 1)
        f.tube("ink", line, 0.0135, 8, up=(1, 0, 0))
        q = np.linspace(-1, 1, 11)
        b = 0.142 + 0.03 * (1 - q * q) - q * math.tan(math.radians(p["brow"] + 4)) * 0.09
        yb = cy + s * (0.01 + q * 0.105)
        f.tube("brow", np.stack([-carved(yb, b) - 0.012, yb, b], 1), [0.008, 0.017, 0.016, 0.006], 8, up=(1, 0, 0))
    # The mouth: two lips, and what is between them when it opens
    u = np.linspace(-1, 1, 17)
    g, w = p["gape"], 0.088 - 0.03 * p["gape"]
    cz = -0.24 + 0.034 * p["smile"] * u * u
    arch = (1 - np.abs(u) ** 2.4) * (0.032 - 0.012 * np.exp(-((u / 0.22) ** 2)))
    t = np.linspace(0, 1, 5)[:, None]
    half = 0.052 * g * np.sqrt(np.maximum(1 - u * u, 0))
    laid(f, "maw", u * w, cz - half * 1.3 + half * 2.3 * t, 0.006)
    laid(f, "lip", u * w * 1.06, cz + half + arch * t, 0.014)
    laid(f, "lip", u * w * 1.02, cz - half * 1.3 - (1 - u * u) * 0.036 * t, 0.014)
    line = np.stack([-carved(u * w, cz) - 0.018, u * w, cz], 1)
    f.tube("mouth", line, 0.0075 * (1 - g) + NONE, 6, up=(1, 0, 0))


def crowned(f, p, m):
    """Her head: the hair of the angel, the face that was missing, and rays around the halo."""
    with f.frame(m), f.turning("z", 0):
        f.ball("hair", (0.05, 0, 0.06), (0.33, 0.325, 0.39), 24)
        f.ball("skin", (0.0, 0, -0.1), (0.24, 0.24, 0.3), 20)
        visage(f, p)
        for s in (-1, 1):
            tress(
                f,
                [
                    (-0.17, s * 0.02, 0.4),
                    (-0.24, s * 0.18, 0.32),
                    (-0.15, s * 0.32, 0.1),
                    (-0.02, s * 0.35, -0.14),
                    (0.05, s * 0.36, -0.38),
                    (0.0, s * 0.4, -0.62),
                    (-0.08, s * 0.44, -0.98),
                ],
                0.105,
            )
            tress(
                f,
                [
                    (-0.02, s * 0.03, 0.44),
                    (-0.05, s * 0.22, 0.35),
                    (0.02, s * 0.35, 0.1),
                    (0.1, s * 0.37, -0.18),
                    (0.14, s * 0.4, -0.5),
                    (0.1, s * 0.47, -0.92),
                    (0.02, s * 0.5, -1.2),
                ],
                0.125,
            )
            tress(
                f,
                [
                    (0.12, s * 0.03, 0.43),
                    (0.14, s * 0.2, 0.35),
                    (0.19, s * 0.31, 0.08),
                    (0.24, s * 0.29, -0.25),
                    (0.28, s * 0.3, -0.6),
                    (0.26, s * 0.34, -1.2),
                ],
                0.145,
            )
            tress(f, [(0.24, s * 0.04, 0.35), (0.32, s * 0.12, 0.12), (0.33, s * 0.13, -0.2), (0.34, s * 0.12, -0.6), (0.32, s * 0.14, -1.3)], 0.155)
        # A wreath in place of the fillet: leaves of gold with a stone over the brow
        for k in range(14):
            a = TAU * (k + 0.5) / 14
            q = v(0.03 - 0.39 * math.cos(a), 0.395 * math.sin(a), 0.235 + 0.05 * math.cos(a))
            with f.frame(aim(q, (-math.cos(a), math.sin(a), 0.35), up=(0, 0, 1)), turn("z", 38 if math.sin(a) > 0 else -38), scale(1.25)):
                f.plate("gilt", [(-0.02, 0), (0.03, -0.045), (0.09, -0.04), (0.15, 0), (0.09, 0.04), (0.03, 0.045)], 0.02)
        a = np.linspace(0, TAU, 41)
        f.tube("gilt", np.stack([0.03 - 0.385 * np.cos(a), 0.39 * np.sin(a), 0.215 + 0.05 * np.cos(a)], 1), 0.026, 8, caps=False)
        f.ball("lake", (-0.385, 0, 0.29), (0.04, 0.062, 0.07), 12)
    # The halo, which can be lost
    seat = m @ move(0.3, 0, 0.12) @ turn("x", p["slip"]) @ turn("y", -90 + abs(p["slip"]) * 0.6)
    off, x, y, z, deg = p["lost"]
    if off > 0:
        there = move(x, y, z) @ turn("z", -44) @ turn("x", 90)
        q = seat * (1 - off) + there * off
        a = unit(q[:3, 0])
        b = unit(q[:3, 1] - a * a.dot(q[:3, 1]))
        seat = np.eye(4)
        seat[:3, 0], seat[:3, 1], seat[:3, 2], seat[:3, 3] = a, b, np.cross(a, b), q[:3, 3]
        seat = seat @ turn("z", deg) @ scale(HEAD)
    lamp = move(0, 0, 60) @ REST_HALO
    with f.passing(seat, lit=lamp), f.named("halo"):
        r = 0.66
        f.lathe("gilt", [(r - 0.13, -0.025), (r, -0.025), (r, 0.025), (r - 0.13, 0.025), (r - 0.13, -0.025)], 48)
        for q in (r - 0.13, r):
            f.ring("gilt", q, 0.022, segs=48, thin=8)
        for k in range(24):
            with f.frame(turn("z", 15 * k + 30 * p["rays"])):
                far = (1.02, 0.86)[k % 2]
                f.plate(("gilt", "gilt2")[k % 2], [(r + 0.02, -0.05), (far, 0), (r + 0.02, 0.05)], 0.03)


# ---------------------------------------------------------------------------------------------------------------------
# What is around her
# ---------------------------------------------------------------------------------------------------------------------
def board(f):
    """All that is left of the block, with some bark on its corner, and her shoes on it."""
    a = np.radians(np.arange(8) * 45 + 22.5)
    f.plate("raw", np.stack([np.cos(a) * 1.16, np.sin(a) * 1.24], 1), 0.2, FLOOR + 0.1)
    f.plate("gilt", np.stack([np.cos(a) * 1.12, np.sin(a) * 1.2], 1), 0.05, FLOOR + 0.225)
    f.plate("raw2", np.stack([np.cos(a) * 1.04, np.sin(a) * 1.12], 1), 0.1, FLOOR + 0.27)
    for x, y, s, deg in (
        (-1.5, -0.4, 1.1, 20),
        (-1.3, -1.0, 0.9, 100),
        (-0.6, -1.5, 1.2, 60),
        (0.3, -1.6, 0.9, 150),
        (-1.6, 0.4, 0.8, 200),
        (0.95, -1.4, 1.0, 10),
        (-1.0, -1.35, 0.8, 250),
        (1.3, -1.0, 0.9, 80),
    ):
        with f.frame(move(x, y, FLOOR + 0.03), turn("z", deg)):
            angel.shaving(f, "cut", s)


def chisel(f):
    """Its edge toward +z, the hand at the origin: as long as a sword by now, and gilded."""
    f.lathe("gilt", [(0.02, -0.42), (0.1, -0.42), (0.11, -0.36), (0.07, -0.3), (0.02, -0.3)], 18)
    f.lathe("lake", [(0.02, -0.31), (0.07, -0.31), (0.062, -0.12), (0.058, 0.08), (0.075, 0.2), (0.02, 0.22)], 16)
    f.lathe("gilt", [(0.02, 0.18), (0.1, 0.18), (0.11, 0.24), (0.075, 0.36), (0.05, 0.4), (0.02, 0.4)], 18)
    with f.frame(UP):
        f.plate("blade", [(-0.075, 0.36), (0.075, 0.36), (0.085, 0.8), (0.21, 1.1), (0.225, 1.56), (-0.225, 1.44), (-0.21, 1.1), (-0.085, 0.8)], 0.06)
        f.plate("edge", [(0.22, 1.38), (0.225, 1.56), (-0.225, 1.44), (-0.22, 1.26)], 0.075)


UP = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)  # a sheet whose y goes along z
LONG = 1.5


def mallet(f):
    """The hand at the origin and the head up along z; it strikes with its ends along x."""
    f.lathe("lake", [(0.02, -0.2), (0.055, -0.2), (0.06, -0.12), (0.048, 0.1), (0.052, 0.5), (0.02, 0.5)], 14)
    f.ball("gilt", (0, 0, -0.22), 0.075, 12)
    f.block("mahogany", (0.76, 0.38, 0.42), (0, 0, 0.56), 0.05)
    for x in (-0.3, 0.3):
        f.block("gilt", (0.09, 0.41, 0.45), (x, 0, 0.56), 0.03)
    for y in (-1, 1):
        with f.frame(move(0, y * 0.19, 0.56), turn("x", -90 * y)):
            f.plate("gilt", stars(8, 0.5) * 0.15, 0.04)


def feather_down(f, q, size, deg, roll):
    """A loose feather, flat to the viewer."""
    with f.frame(move(*q), SHEET, turn("z", deg), turn("x", roll), scale(max(size, NONE))):
        f.plate("gilt", angel.blade(0.62, 0.2, 0.12), 0.02)
        x = np.linspace(-0.12, 0.93, 7)
        drawn(f, "vein", np.stack([x * 0.62, -0.12 * x**2 * 0.62], 1), 0.02)


def loose(f, p, hide):
    """One feather that sinks to the floor and swings on its way, and seven when she falls."""
    t = p["plume"]
    q = v(0.95, -1.5, 2.6) + SHEET[:3, 0] * 0.3 * math.sin(t * 9) + v(0, 0, -(2.6 - FLOOR - 0.1) * t)
    feather_down(f, q if 0 < t < 1 else hide, min(1, t * 6, (1 - t) * 9) if 0 < t < 1 else 0, 200 + 34 * math.cos(t * 9), 0)
    t = p["moult"]
    rng = np.random.default_rng(8)
    for k in range(8):
        x, high, late, turns, deg = (1, -1)[k % 2] * rng.uniform(0.9, 2.2), rng.uniform(3.2, 5.0), 0.05 * k, rng.uniform(5, 9), rng.uniform(150, 390)
        u = float(np.clip((t - late) / 0.62, 0, 1))
        far = 1.12 + 0.12 * (k % 3)  # before her, but not before her face
        q = v(0, 0, 0) + SHEET[:3, 0] * (x + 0.26 * math.sin(u * turns) * (1 - u)) + v(-0.67, -0.74, 0) * far
        q[2] = high + (FLOOR + 0.5 - high) * u
        down = u >= 1
        feather_down(f, q if u > 0 else hide, min(1.0, u * 8), deg + (0 if down else 40 * math.cos(u * turns)), 62 * u)


def flying(f, p, hide):
    """Flakes of gold and paint."""
    t = p["burst"]
    there = 0 < t < 1
    rng = np.random.default_rng(4)
    for k in range(16):
        a, up, far, s, deg = rng.uniform(100, 280), rng.uniform(0.6, 2.4), rng.uniform(0.7, 2.0), rng.uniform(0.8, 1.6), rng.uniform(0, 360)
        g = v(math.cos(math.radians(a)), math.sin(math.radians(a)), 0)
        q = v(-0.3, -0.3, 3.6 - 0.14 * k) + g * (0.3 + far * t) + v(0, 0, up * t - 3.0 * t * t)
        with f.frame(
            move(*(q if there else hide)), turn("z", deg), turn("y", 700 * t + deg), scale(s * min(1, t * 8, (1 - t) * 4) if there else NONE)
        ):
            angel.shaving(f, ("flake", "gilt")[k % 2], 1.1)


def struck(f, t, tip, hide):
    """The blow: a star at the edge of the chisel, and what it takes off."""
    there = 0 < t < 1
    here = at(np.eye(4), *(tip if there else hide))
    with f.frame(
        move(*here), SHEET, move(0.42, 0, 0.4), turn("z", 10 + 20 * t), scale(max(0.8 * min(1, t * 5) * (1 - t) ** 0.6, NONE) if there else NONE)
    ):
        f.plate("ring", stars(8, 0.36) * np.where(np.arange(16) % 4 == 2, 0.66, 1.0)[:, None], 0.02)
        f.plate("glow", stars(8, 0.4) * 0.55, 0.05)
    rng = np.random.default_rng(12)
    for k in range(12):
        a, far, s = math.radians(rng.uniform(-78, 100)), rng.uniform(0.7, 1.9), rng.uniform(0.8, 1.6)
        q = here + SHEET[:3, 0] * math.cos(a) * far * t + SHEET[:3, 1] * (math.sin(a) * far * t * 1.2 - 1.6 * t * t) + SHEET[:3, 2] * 0.5
        with f.frame(
            move(*(q if there else hide)), SHEET, turn("z", math.degrees(a) + 400 * t), scale(s * min(1, t * 8, (1 - t) * 3) if there else NONE)
        ):
            f.plate(("gilt", "cut")[k % 2], [(-0.12, -0.02), (0.02, -0.05), (0.13, 0.0), (0.0, 0.045)], 0.02)


# ---------------------------------------------------------------------------------------------------------------------
# All of her
# ---------------------------------------------------------------------------------------------------------------------
REST_HALO = move(-0.05, 0, 4.5) @ turn("z", 24) @ turn("y", -97)


def finished(**pose):
    p = {**REST, **pose}
    f = Foe()
    board(f)
    x, y, z = p["place"]
    low = move(x, y, z) @ turn("z", p["spin"]) @ move(0, 0, HEM) @ turn("y", -p["tilt"]) @ move(0, 0, -HEM)
    chest = low @ move(0, 0, WAIST - p["sink"]) @ turn("z", p["twist"]) @ turn("y", -p["lean"]) @ turn("x", p["roll"]) @ move(0, 0, -WAIST)
    # Both wings are lit as they hang at rest; the near one shows its other side when it has swung past the viewer, and gets the light of that side
    for name, side in (("wing2", 1), ("wing", -1)):
        sweep, lift, spread, fan = p[name]
        dx, dy, dz = p["shift"] if side < 0 else (0, 0, 0)
        past = side < 0 and sweep < -(VIEW["yaw"] + p["spin"] + p["twist"])
        was = REST[name]
        lamp = move(0, 0, 60 + 30 * past) @ hung((0, 0, 0), -138 if past else was[0], side) @ turn("z", was[1])
        there = chest @ move(ROOT[0] + dx, side * ROOT[1] + dy, ROOT[2] + dz) @ hung((0, 0, 0), sweep, side) @ turn("z", lift) @ scale(1.12)
        with f.passing(there, lit=lamp), f.named(name):
            gilded(f, dict(open=spread, ruffle=fan))
    body = Gown(low, chest, p)
    with f.named("figure"):
        dressed(f, body)
        neck = chest @ move(-0.01, 0, 3.7)
        f.tube("skin", [at(neck, 0.02, 0, -0.1), at(neck, -0.02, 0, 0.12), at(neck, -0.05, 0, 0.32)], [0.15, 0.115, 0.125], 18)
        for s in (-1, 1):
            f.ball("lake", body.at(HEM + 0.06, 180 - s * 19, 0.0), (0.2, 0.12, 0.1), 16)
    with f.named("head"):
        crowned(
            f,
            p,
            neck @ move(-0.03, 0, 0.14) @ turn("z", p["look"]) @ turn("y", -p["nod"]) @ turn("x", p["cock"]) @ move(-0.05, 0, 0.45) @ scale(HEAD),
        )
    tip = v(0, 0, 0)
    turned = chest[:3, :3]
    for k, (side, hand, tool) in enumerate(((1, "far", mallet), (-1, "near", chisel))):
        a, b = at(chest, 0.0, side * 0.44, 3.46), at(chest, *p[hand])
        elbow, b = bent(a, b, UPPER, FORE, turned @ v(0.35, side * 0.9 * (1 - 0.9 * p["tuck"] * k), -0.75))
        with f.named(("armf", "armn")[k]):
            sleeve(f, a, elbow, b, *((0.52, 0.22, 0.05), (0.78, 0.32, 0.22))[k])
        up, off = p[("mallet", "chisel")[k]]
        if k:
            grip = aim(b, turned @ way(up, off), up=turned @ v(0, 0, 1))
        else:  # the head of the mallet lies along the chisel
            grip = aim(b, turned @ way(up, off), up=turned @ way(*p["chisel"]))
        with f.named(("handf", "handn")[k]):
            fist(f, grip, b - unit(b - elbow) * 0.12)
        off, x, y, z, deg = p["drop"][1 - k]
        if off > 0:
            grip = (
                move(*(b * (1 - off) + v(x, y, z) * off)) @ turn("z", p["lie"][k]) @ turn("y", deg) @ turn("z", 78 * k * off)
            )  # the blade lies flat
        with f.passing(grip), f.named(("mallet", "chisel")[k]):
            tool(f)
            if k:
                tip = at(f.at, 0, 0, LONG)
    hide = at(low, 0, 0, 1.0)
    loose(f, p, hide)
    flying(f, p, hide)
    struck(f, p["spark"], tip, hide)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How she moves
# ---------------------------------------------------------------------------------------------------------------------
def idle(i):
    """Her wings breathe, the rays go round her head, she blinks, and a feather comes down."""
    w = i / 24 * TAU
    s, late = math.sin(w), math.sin(w - 0.9)
    a, b = REST["wing"], REST["wing2"]
    x, y, z = REST["near"]
    u, u2, u3 = REST["far"]
    return dict(
        wing=(a[0] + 2 * late, a[1] + 5 * s, a[2] + 0.07 * s, 0.5 * late),
        wing2=(b[0] - 2 * late, b[1] + 5 * s, b[2] + 0.07 * s, 0.5 * late),
        lean=REST["lean"] - 0.8 * s,
        nod=REST["nod"] - 1.2 * late,
        near=(x, y, z + 0.03 * late),
        far=(u, u2, u3 + 0.03 * late),
        lids=REST["lids"] + (0.0, 0.0, 0.75, 0.75, 0.3, 0.0)[i - 17] if 17 <= i <= 22 else REST["lids"],
        rays=i / 24,
        plume=min(1.0, max(0.0, (i - 1) / 19)),
    )


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    return {**START, **play(i, START, poses, **fixed)}


def hit(i):
    """Gold and paint fly off her. She did not think that it could still be done."""
    back = dict(
        tilt=-5.0,
        lean=-12.0,
        twist=5.0,
        nod=-8.0,
        cock=-9.0,
        look=26.0,
        trail=(-0.1, 0.0),
        near=(-0.9, -0.5, 3.0),
        chisel=(-30.0, 14.0),
        far=(-0.62, 1.0, 3.55),
        mallet=(86.0, 26.0),
        wing=(28.0, 51.0, 0.35, 0.6),
        wing2=(-28.0, 52.0, 0.4, 0.8),
        lids=0.0,
        brow=16.0,
        gape=1.0,
        smile=-0.4,
        slip=-14.0,
    )
    over = {
        **back,
        "tilt": -1.5,
        "lean": -4.0,
        "nod": 6.0,
        "look": 34.0,
        "wing": (36.0, 27.0, 0.34, -0.4),
        "wing2": (-26.0, 27.0, 0.36, -0.4),
        "slip": 9.0,
        "gape": 0.5,
        "trail": (0.05, 0.0),
    }
    fore = dict(lean=5.0, nod=12.0, look=28.0, lids=0.4, brow=-14.0, gape=0.0, smile=-0.5, slip=-3.0)
    return act(
        i,
        [(0, {}), (1, back), (3, over), (5, fore), (7, {})],
        burst=(0, 0.12, 0.28, 0.44, 0.6, 0.76, 0.92, 0)[i],
        rays=0.5 * math.sin(math.pi * i / 7),
    )


def strike(i):
    """The wings take her up. She sets the chisel on the hero, and as they beat down she comes with it and the mallet falls on its end."""
    aimed = dict(
        place=(0.04, 0.0, 0.16),
        tilt=2.0,
        twist=-4.0,
        lean=0.0,
        look=14.0,
        nod=6.0,
        trail=(-0.06, 0.0),
        near=(-0.95, -0.3, 3.0),
        chisel=(-6.0, -16.0),
        far=(-0.62, 0.85, 3.85),
        mallet=(92.0, 6.0),
        wing=(36.0, 44.0, 0.42, 0.3),
        wing2=(-28.0, 46.0, 0.42, 0.3),
        lids=0.4,
        brow=-14.0,
        smile=-0.3,
    )
    wound = {
        **aimed,
        "place": (0.1, 0.0, 0.28),
        "tilt": -2.0,
        "lean": -7.0,
        "far": (-0.5, 0.86, 4.1),
        "mallet": (112.0, 0.0),
        "wing": (32.0, 52.0, 0.4, 0.5),
        "wing2": (-30.0, 52.0, 0.4, 0.5),
        "trail": (-0.16, 0.0),
        "flare": 0.08,
    }
    dash = {
        **aimed,
        "place": (-0.3, 0.0, 0.36),
        "tilt": 12.0,
        "lean": 8.0,
        "twist": -10.0,
        "nod": 2.0,
        "near": (-1.3, -0.16, 3.05),
        "chisel": (-2.0, -22.0),
        "far": (-0.6, 0.72, 4.0),
        "mallet": (92.0, -14.0),
        "wing": (54.0, 24.0, 0.7, -0.4),
        "wing2": (0.0, 34.0, 0.6, -0.4),
        "trail": (0.4, 0.0),
        "tuck": 0.5,
        "lids": 0.1,
        "brow": -20.0,
        "gape": 0.4,
    }
    blow = {
        **dash,
        "place": (-0.32, 0.1, 0.3),
        "tilt": 17.0,
        "lean": 12.0,
        "twist": -14.0,
        "nod": -4.0,
        "near": (-1.3, 0.0, 3.05),
        "chisel": (12.0, -24.0),
        "far": (-0.62, -0.02, 3.3),
        "mallet": (-44.0, 76.0),
        "wing": (64.0, 0.0, 0.85, 0.6),
        "wing2": (26.0, 14.0, 0.8, 0.6),
        "trail": (0.75, 0.0),
        "tuck": 0.8,
        "gape": 0.8,
        "slip": -6.0,
    }
    after = {
        **blow,
        "place": (-0.26, 0.08, 0.26),
        "tilt": 13.0,
        "lean": 9.0,
        "wing": (60.0, 6.0, 0.78, -0.3),
        "wing2": (20.0, 18.0, 0.74, -0.3),
        "far": (-0.5, 0.05, 3.46),
        "mallet": (-20.0, 70.0),
        "trail": (0.5, 0.0),
        "gape": 0.4,
    }
    back = dict(
        place=(-0.12, 0.0, 0.14),
        tilt=2.0,
        lean=2.0,
        look=20.0,
        near=(-0.9, -0.3, 2.85),
        chisel=(-34.0, -8.0),
        far=(-0.3, 1.0, 3.35),
        mallet=(80.0, 24.0),
        wing=(44.0, 36.0, 0.42, 0.2),
        wing2=(-18.0, 40.0, 0.42, 0.2),
        lids=0.3,
        brow=-6.0,
        trail=(0.1, 0.0),
    )
    return act(
        i,
        [(0, {}), (3, aimed), (5, wound), (6, dash), (7, blow), (8, blow), (9, after), (11, back), (13, {})],
        spark=(0, 0, 0, 0, 0, 0, 0, 0.14, 0.34, 0.55, 0.78, 1, 0, 0)[i],
        rays=math.sin(math.pi * i / 13),
    )


def fall(i):
    """The tools slip from her hands and she looks after them. She goes down on her knees, lets both wings sink about her like a cloak and shuts her
    eyes. The halo rolls away and stops against the mallet. She is finished."""
    stiff = dict(
        lean=-9.0,
        nod=-9.0,
        look=28.0,
        cock=-6.0,
        near=(-0.85, -0.5, 3.0),
        far=(-0.2, 1.05, 3.6),
        wing=(28.0, 50.0, 0.36, 0.6),
        wing2=(-28.0, 52.0, 0.4, 0.8),
        lids=0.0,
        brow=18.0,
        gape=0.9,
        smile=-0.5,
        slip=-10.0,
        tilt=-3.0,
    )
    limp = dict(
        lean=9.0,
        nod=24.0,
        look=24.0,
        cock=8.0,
        sink=0.35,
        near=(-0.8, -0.3, 2.85),
        far=(-0.78, 0.42, 2.85),
        wing=(44.0, -10.0, 0.4, 0.0),
        wing2=(-24.0, -8.0, 0.4, 0.0),
        lids=0.5,
        brow=14.0,
        gape=0.2,
        smile=-0.2,
        slip=16.0,
    )
    knees = {
        **limp,
        "sink": 1.42,
        "lean": 13.0,
        "nod": 14.0,
        "near": (-0.62, -0.1, 2.96),
        "far": (-0.6, 0.12, 3.04),
        "wing": (30.0, 8.0, 0.4, 0.8),
        "wing2": (-30.0, 10.0, 0.4, 0.8),
        "slip": 34.0,
        "lids": 0.6,
        "gape": 0.0,
        "smile": 0.2,
    }
    close = {
        **knees,
        "sink": 1.5,
        "lean": 15.0,
        "nod": 12.0,
        "tuck": 1.0,
        "wing": (24.0, -10.0, 0.26, 0.3),
        "wing2": (-34.0, -8.0, 0.26, 0.2),
        "lids": 0.8,
        "smile": 0.7,
        "brow": 6.0,
    }
    end = {
        **close,
        "sink": 1.56,
        "lean": 17.0,
        "nod": 13.0,
        "cock": 11.0,
        "wing": (18.0, -20.0, 0.2, -0.2),
        "wing2": (-42.0, -18.0, 0.2, 0.0),
        "lids": 0.98,
        "smile": 1.0,
    }
    t = lambda a, b: float(np.clip((i - a) / (b - a), 0, 1))
    hop = lambda k: (0.0, 1.0, 0.0)[i - k] if k <= i <= k + 2 else 0.0
    m, c = t(2, 6), t(3, 7)
    lost = keys(
        i,
        dict(
            q=[
                (7, (0, -1.0, -0.9, 3.4, 0.0)),
                (8, (0.7, -1.4, -0.7, 2.7, 0.0)),
                (9, (1, -1.7, -0.35, 1.3, 40.0)),
                (10, (1, -1.95, -0.05, 0.78, 88.0)),
                (11, (1, -2.08, 0.08, 0.98, 116.0)),
                (12, (1, -2.2, 0.2, 0.73, 142.0)),
                (13, (1, -2.26, 0.26, 0.7, 154.0)),
                (15, (1, -2.28, 0.28, 0.69, 158.0)),
            ]
        ),
    )["q"]
    return act(
        i,
        [(0, {}), (1, stiff), (2, stiff), (5, limp), (8, knees), (11, close), (13, end), (15, end)],
        drop=(
            (min(1.0, c * 3), -1.24, -0.8, 2.4 - (2.32 - FLOOR) * c**2 + 0.12 * hop(7), 90.0 + 180 * (1 - c)),
            (min(1.0, m * 3), -0.9, 1.25, 2.7 - (2.48 - FLOOR) * m**2 + 0.16 * hop(6), 90.0 + 270 * (1 - m)),
        ),
        lost=lost,
        moult=t(2, 15),
        rays=0.0,
    )


STUFFS = angel.STUFFS | dict(
    linen=stuff((255, 246, 226), (96, 66, 50), 0.9, 0.36),
    lime=stuff((255, 246, 226), (96, 66, 50), 0.9, 0.36),
    skin=stuff((255, 220, 188), (112, 56, 42), 1.0, 0.08),
    blush=stuff((250, 170, 146), (150, 70, 60), 1.0, 0.0, 0.0),
    eye=stuff((255, 252, 244), (60, 40, 50), 1.0, 0.0, 0.0, True),
    iris=stuff((52, 116, 196), (14, 30, 70), 1.0, 0.0, 0.0, True),
    brow=stuff((150, 84, 36), (80, 36, 14), 1.0, 0.0, 0.0),
    lip=stuff((216, 74, 70), (110, 20, 26), 1.0, 0.0, 0.5),
    mouth=stuff((104, 24, 32), (60, 10, 18), 1.0, 0.0, 0.0),
    hair=stuff((236, 160, 70), (92, 44, 10), 1.0, 0.36),
    azure=stuff((56, 104, 184), (12, 24, 64), 1.0, 0.34, 0.86),  # from 0.9 on, dark things get a white line along their edge
    blade=stuff((214, 226, 242), (40, 48, 74), 1.0, 0.24),
    edge=stuff((250, 252, 255), (60, 70, 96), 0.7, 0.0),
    flake=stuff((92, 140, 210), (16, 30, 70), 1.0, 0.1, 0.7),
    ring=stuff((255, 246, 214), (150, 96, 20), 0.9, 0.0, 0.8, True),
)

FOES = {
    "angel_boss": dict(
        make=finished,
        clips=dict(idle=idle, hit=hit, strike=strike, fall=fall),
        room=(62, 26, 30),
        boss=True,
        stuffs=STUFFS,
        **VIEW,
    ),
}
