"""The Washers at the Ford: what the Dye Wraith becomes on the last floor. In the old stories three women stand at the ford and wash the linen of
whoever is about to die. Here they stand round one great copper, one bleached, one indigo and one red, and all six arms wring one cloth.

Each of them is the woman of wraith.py in a frame of her own, turned round the copper: x is how far she is from its middle, and she faces it. The
cloth belongs to no one of them; it is given in the plane of the sheet, and the hands go where it goes.
"""

from __future__ import annotations

import math

import numpy as np

from kit import TAU, apply, curve, move, scale, stuff, turn, unit, v
from steam import drift, wisp
from still import play
from wraith import (INDIGO, LEVEL, NONE, PAN, RED, RIM, SHEET, VIEW, WHITE, Cloth, Wash, arm, copper, cord, drops, gown, grid, lights, pegs, pleat,
    shawl, tail,
                    tint)

WIDE, TALL = 1.26, 1.12  # how much larger the copper is than hers
EDGE, DYE = 1.38 * WIDE, LEVEL * TALL
WHERE = (150.0, 92.0, 30.0)  # where they stand round it as it is seen: 0 is right, 90 behind it, 180 left
DYES = ("_white", "_blue", "_red")

LEFT = (
    (2.55, 0.0, 0.03, 1.1, 1.05, 0.0),
    (2.6, 0.0, 0.75, 0.84, 0.8, 0.0),
    (2.66, 0.0, 1.65, 0.74, 0.7, 0.0),
    (2.58, 0.0, 2.4, 0.66, 0.6, 0.0),
    (2.3, 0.0, 3.1, 0.82, 0.7, 0.0),
    (1.86, 0.06, 3.66, 0.78, 0.6, 0.0),
    (1.46, 0.2, 4.02, 0.46, 0.44, 0.0),
    (1.22, 0.42, 4.12, 0.58, 0.58, 0.0),
    (0.98, 0.84, 4.0, 0.5, 0.54, 0.0),
)
MIDDLE = (
    (2.5, 0.0, 0.03, 1.25, 1.1, 0.0),
    (2.52, 0.0, 1.05, 0.98, 0.86, 0.0),
    (2.56, 0.0, 2.3, 0.86, 0.78, 0.0),
    (2.52, 0.0, 3.4, 0.78, 0.68, 0.0),
    (2.52, 0.0, 4.4, 0.96, 0.76, 0.0),
    (2.18, 0.02, 5.12, 0.86, 0.64, 0.0),
    (1.72, 0.06, 5.46, 0.5, 0.48, 0.0),
    (1.46, 0.16, 5.54, 0.62, 0.62, 0.0),
    (1.02, 0.4, 5.38, 0.54, 0.58, 0.0),
)
RIGHT = (
    (2.6, 0.0, 0.03, 1.2, 1.12, 0.0),
    (2.66, 0.0, 0.75, 0.9, 0.84, 0.0),
    (2.72, 0.0, 1.65, 0.78, 0.74, 0.0),
    (2.62, 0.0, 2.4, 0.68, 0.62, 0.0),
    (2.36, 0.0, 3.1, 0.84, 0.72, 0.0),
    (1.96, 0.0, 3.62, 0.8, 0.62, 0.0),
    (1.58, -0.06, 3.86, 0.46, 0.44, 0.0),
    (1.34, -0.18, 3.9, 0.58, 0.58, 0.0),
    (0.96, -0.6, 3.76, 0.5, 0.54, 0.0),
)
HANG = ((0, 0, 0), (-0.1, -0.35, -0.6), (-0.2, -0.45, -1.2), (-0.3, -0.4, -1.8), (-0.3, -0.3, -2.3))
SHAWL = (
    ((0, 0, 0), (0.12, -0.16, -0.3), (0.2, -0.24, -0.75), (0.2, -0.26, -1.2), (0.16, -0.24, -1.6)),
    ((0, 0, 0), (0.26, 0.0, -0.3), (0.36, 0.0, -0.85), (0.36, 0.0, -1.45), (0.3, 0.0, -1.95)),
    ((0, 0, 0), (0.12, 0.16, -0.3), (0.2, 0.24, -0.7), (0.2, 0.26, -1.15), (0.16, 0.24, -1.5)),
)
mirror = lambda way: tuple((x, -y, z) for x, y, z in way)

REST = dict(
    body=(LEFT, MIDDLE, RIGHT),
    flare=(1.0, 1.0, 1.0),
    grip=((1.0, 1.0),) * 3,
    near=(HANG,) * 3,
    far=(mirror(HANG),) * 3,
    tails=(SHAWL,) * 3,
    # The cloth, from the end that hangs down on the left to the one on the right: right, toward the viewer, and up, from the middle of the copper
    rope=((-0.8, 0.6, 1.2), (-1.2, 0.6, 1.8), (-1.3, 0.3, 2.42), (-0.72, 0.25, 2.32), (0.0, 0.05, 3.02), (0.72, 0.25, 2.26), (1.3, 0.3, 2.32),
    (1.18, 0.6, 1.74),
          (0.78, 0.6, 1.2)),
    holds=((0.3, 0.2), (0.545, 0.455), (0.8, 0.7)),  # where on it the hands are: near and far of each
    wring=0.0,  # how much farther it is wrung, in turns between two pairs of hands
    open=0.0,  # 1: its left end has come undone and is a sheet
    drip=0.0,
    dye=(0.0, 0.0, 0.0),
    whirl=0.0,
    lit=(1.0, 1.0, 1.0),
    soul=(0.0, 0.0, 0.0),
    splash=((0, 0, 0, 0, 0), (0, 0, 0, 0, 0)),
    spill=0.0,
    live=0.0,
    fire=1.0,
    steam=(),
)


class Names(dict):
    """The stuffs of a creature; while `end` is set, those that `own` lists get it behind their names."""

    end, own = "", frozenset(("cloth", "wet", "hem", "trim", "cowl", "cord", "peg", "halo", "light", "spark"))

    def setdefault(self, name, number):
        return super().setdefault(name + self.end if name in self.own else name, number)


def seen(right, near, up):
    """A place given as it is seen, from the middle of the copper."""
    return PAN + v(*SHEET[:3, 0]) * right - unit(v(SHEET[0, 2] * -1, SHEET[1, 2] * -1, 0)) * near + v(0, 0, up)


def stand(k):
    """The frame of one of them."""
    return move(*PAN) @ turn("z", WHERE[k] - VIEW["yaw"])


def linen(f, p):
    """The one cloth they have: wrung between every pair of hands, and red at both ends from what it has been in."""
    way = np.array([seen(*q) for q in p["rope"]])
    path = curve(way, 150)
    path[:, 2] = np.maximum(path[:, 2], 0.3)
    s = np.linspace(0, 1, 150)
    hands = sorted(u for pair in p["holds"] for u in pair)
    thin = np.min([1 - 0.42 * np.exp(-(((s - u) / 0.022) ** 2)) for u in hands], axis=0)
    r = np.interp(s, (0, 0.03, 0.12, 0.5, 0.88, 0.97, 1), (0.05 + 0.2 * p["open"], 0.3, 0.33, 0.33, 0.33, 0.3, 0.05)) * thin
    undone = p["open"] * np.clip((0.31 - s) / 0.24, 0, 1) ** 0.75
    twist = 4.5 * s + p["wring"] * np.sin(s * math.pi * 6)
    # Undone it turns its broad side to the viewer
    d = np.gradient(path, axis=0)
    z = d / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
    x = np.cross(z, SHEET[:3, 2] + 1e-3)
    x /= np.maximum(np.linalg.norm(x, axis=1), 1e-9)[:, None]
    k = 44
    a = np.linspace(0, TAU, k + 1)
    b = a[None, :] - (twist * (1 - undone))[:, None] * TAU
    w = r[:, None] * (1 + 2.7 * undone[:, None] * (1 + 0.16 * np.sin(s * 40))[:, None]) * (
        1 + (0.2 - 0.1 * undone)[:, None] * pleat(4 * (a / TAU + 0.03 * np.sin(2 * a + 1)))[None, :])
    y = np.cross(z, x)
    deep = np.sin(b) * w * (1 - 0.93 * undone[:, None]) + undone[:, None] * 0.13 * np.sin(8 * np.cos(b) + 3 * s[:, None])  # a sheet hangs in folds
    pts = path[:, None] + x[:, None] * (np.cos(b) * w)[..., None] + y[:, None] * deep[..., None]
    # and its hem is torn: the first rows reach out farther in some places than in others
    side = np.cos(b)
    torn = 0.2 * np.sin(6.5 * side + 0.6) + 0.13 * np.sin(15 * side) - 0.3 * side**2
    pts -= z[:, None] * (torn * undone[:, None] * np.clip(1 - s / 0.16, 0, 1)[:, None] ** 1.5)[..., None]
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    grid(f, "linen", pts, a[None, :] * 0.28, far[:, None], 0.28)
    # What it has soaked up
    row, column = np.arange(149).repeat(2 * k), np.tile(np.arange(k).repeat(2), 149) / k * TAU
    for mat, u, seed in (("stain", 0.14, 0.4), ("blood", 0.08, 2.0)):
        edge = 150 * (u + 0.018 * np.sin(2 * column + seed) + 0.014 * np.sin(5 * column + 2 * seed))
        tint(f, mat, (row < edge) | (row > 150 - edge))
    return path


def dripping(f, p, path):
    """Drops that run together at the lowest places of the cloth."""
    s = np.linspace(0, 1, len(path))
    for i, (u, off) in enumerate(((0.36, 0.0), (0.64, 0.5), (0.1, 0.3), (0.9, 0.8))):
        at = np.array([np.interp(u, s, path[:, j]) for j in range(3)]) - v(0, 0, 0.24)
        t = (p["drip"] + off) % 1
        fell = max(t - 0.4, 0) / 0.6
        z = at[2] - (at[2] - DYE) * fell**1.8
        size = 0.085 * min(1.0, t / 0.4) * (1 if fell < 0.97 else 0)
        with f.passing(move(at[0], at[1], z), scale(max(size, NONE))):
            f.lathe("dye", [(0.05, -1.0), (0.7, -0.7), (0.98, -0.1), (0.7, 0.5), (0.05, 1.8)], 12, crease=170)


def sister(f, p, k, path):
    m = stand(k)
    back = np.linalg.inv(m)
    s = np.linspace(0, 1, len(path))
    on = lambda u: apply(back, np.array([[np.interp(u, s, path[:, j]) for j in range(3)]]))[0]
    mine = {q: p[q][k] for q in ("grip", "near", "far", "flare", "lit", "soul")}
    f.mats.end = DYES[k]
    with f.frame(m):
        cl = Cloth(p["body"][k], mine["flare"])
        gown(f, cl)
        lights(f, cl, {**mine, "lit": mine["lit"] * 1.25}, REST["body"][k][-1][:3])
        cord(f, cl)
        ends = shawl(f, cl)
        pegs(f, cl)
        for at, offsets in zip(ends, p["tails"][k]):
            tail(f, at, offsets)
        for i, side in ((0, -1), (1, 1)):
            u = p["holds"][k][i]
            arm(f, cl, {**mine, "stick": (on(u - 0.03), on(u + 0.03)), "holds": (0.5, 0.5)}, side)
    f.mats.end = ""


STEAM = ((-1.3, 1.1, 1.55, -0.95, 1.2, 135), (0.1, 1.2, 1.5, 0.35, 0.95, 60), (-1.6, 0.4, 1.6, -1.3, 1.7, 125))


def washers(**change):
    p = {**REST, **change, "brim": 1.0}
    f = Wash()
    f.mats = Names()
    f.live = p["live"] > 0
    with f.frame(move(*PAN), scale(WIDE, WIDE, TALL), move(*-PAN)):
        copper(f, p)
        drops(f, p)
    path = linen(f, p)
    dripping(f, p, path)
    for k in range(3):
        sister(f, p, k, path)
    for i, (right, near, z, across, up, lean) in enumerate(STEAM):
        age, size = p["steam"][i] if i < len(p["steam"]) else (0.0, 0.0)
        far = 1 - (1 - age) ** 1.6
        wisp(f, SHEET, drift(SHEET, seen(right, near, z), across * far, up * far), size, age, seed=i, lean=lean)
    return f


def breath(phase):
    return tuple(((phase + off) % 1.0, size) for off, size in ((0.15, 0.46), (0.5, 0.4), (0.8, 0.42)))


def swayed(body, x, y, z):
    """The upper part moved, the hem not."""
    return tuple((bx + x * k, by + y * k, bz + z * k, *more) for (bx, by, bz, *more), k in zip(body, (0, 0.04, 0.18, 0.4, 0.7, 0.9, 1, 1, 1)))


def idle(i):
    """They wring in turn, one after the other, as in a round: whoever pulls leans back, and the cloth goes with her."""
    q = i / 24
    pull = [math.sin(q * TAU - k * TAU / 3) for k in range(3)]
    late = [math.sin(q * TAU - k * TAU / 3 - 0.8) for k in range(3)]
    body = tuple(swayed(b, 0.11 * pull[k], 0.04 * late[k], 0.05 * late[k]) for k, b in enumerate(REST["body"]))
    rope = []
    for j, (r, n, z) in enumerate(REST["rope"]):
        k = (0, 0, 0, None, 1, None, 2, 2, 2)[j]
        if k is None:
            a, b = ((0, 1) if j == 3 else (1, 2))
            z += 0.05 * (late[a] + late[b]) / 2 - 0.05 * math.sin(q * TAU * 2 + j)
        else:
            r, n, z = r + (-0.07, 0.0, 0.07)[k] * pull[k], n - 0.05 * pull[k], z + 0.05 * late[k] * (j not in (0, 8))
        rope.append((r, n, z))
    tails = tuple(tuple(tuple((x + 0.05 * j / 4 * late[k], y, z) for j, (x, y, z) in enumerate(t)) for t in SHAWL) for k in range(3))
    return dict(body=body, rope=tuple(rope), tails=tails, wring=0.45 + 0.35 * math.sin(q * TAU), drip=q, whirl=q,
        dye=(0.02 * pull[0], 0.02 * pull[1], 0.0), steam=breath(q))


START = {**REST, **idle(0)}
OWN = lambda table, end: {k + end: s for k, s in table.items() if k in Names.own}
def leaning(k, right, away, up, body=None, hood=None):
    """One of them leans so far as it is seen; `hood` gives other places for her last two, where the hood is."""
    q = math.radians(WHERE[k])
    c, s = math.cos(q), math.sin(q)
    body = body or REST["body"][k]
    if hood:
        body = (*body[:7], *((*at, *more[3:]) for at, more in zip(hood, body[7:])))
    return swayed(body, right * c + away * s, -right * s + away * c, up)


def act(i, poses, **fixed):
    return {**START, **play(i, START, poses, **fixed)}


def hit(i):
    """All three are thrown back from the copper, the cloth jerks taut between them, and the dye goes over the edge."""
    knock = dict(
        body=(leaning(0, 0.12, 0.5, 0.2), leaning(1, 0.42, 0.42, 0.16), leaning(2, 0.42, 0.34, 0.2)),
        flare=(1.3, 1.34, 1.3),
        lit=(0.6, 0.6, 0.6),
        rope=((-0.8, 0.6, 1.2), (-1.15, 0.45, 1.95), (-1.12, 0.05, 2.75), (-0.5, -0.05, 3.05), (0.12, -0.25, 3.35), (0.8, -0.05, 3.0),
        (1.5, 0.1, 2.75), (1.4, 0.5, 1.95),
              (0.78, 0.6, 1.2)),
        tails=(tuple(blown(t, 0.5, 0.95) for t in SHAWL),) * 3,
        dye=(-0.09, 0.05, 0.12),
    )
    over = dict(
        body=(leaning(0, -0.12, -0.18, -0.16), leaning(1, -0.18, -0.2, -0.18), leaning(2, -0.24, -0.12, -0.14)),
        flare=(0.88, 0.88, 0.88),
        lit=(1.15, 1.15, 1.15),
        rope=((-0.8, 0.6, 1.2), (-1.24, 0.7, 1.7), (-1.4, 0.4, 2.25), (-0.8, 0.45, 2.0), (-0.1, 0.25, 2.7), (0.64, 0.45, 1.95), (1.16, 0.45, 2.15),
        (1.1, 0.7, 1.65), (0.78, 0.6, 1.2)),
        tails=(tuple(blown(t, -0.2, 0.05) for t in SHAWL),) * 3,
        dye=(0.07, -0.03, 0.0),
    )
    t = i / 7 if i < 7 else 0.0
    return act(
        i, [(0, {}), (1, knock), (2, knock), (4, over), (7, {})], live=min(i, 7 - i), whirl=i / 7 % 1, drip=i / 7 % 1, steam=breath(i / 7 % 1),
        spill=t,
        splash=((-1.2, -0.6, 1.4, t, 1.2), (0.3, -0.4, 1.4, t, 1.0)) if t else REST["splash"],
    )


def blown(way, back, up):
    """An end of a shawl that flies."""
    return tuple((x + back * (j / 4) ** 1.5, y, z + up * (j / 4) ** 1.5) for j, (x, y, z) in enumerate(way))


def strike(i):
    """They haul the cloth out of the copper and over their shoulders, and bring it down together. Its end opens as it lands: it is a shroud."""
    heave = dict(
        body=(leaning(0, 0.3, 0.1, -0.1), leaning(1, 0.45, 0.1, -0.05), leaning(2, 0.5, 0.05, -0.1)),
        rope=((0.2, 0.5, 2.2), (-0.35, 0.4, 2.9), (-0.7, 0.3, 3.3), (-0.3, 0.2, 3.3), (0.35, 0.05, 3.7), (1.0, 0.2, 3.1), (1.5, 0.3, 2.7),
        (1.3, 0.55, 1.9), (0.8, 0.6, 1.2)),
        holds=((0.36, 0.28), (0.56, 0.49), (0.79, 0.71)), dye=(-0.05, 0.0, 0.15),
    )
    back = dict(
        body=(leaning(0, 0.62, 0.12, 0.2), leaning(1, 0.75, 0.2, 0.12), leaning(2, 0.6, 0.12, 0.12)),
        rope=((2.7, 0.1, 5.3), (2.1, 0.1, 5.85), (1.2, 0.1, 5.7), (0.45, 0.15, 5.0), (0.3, 0.1, 4.3), (0.75, 0.2, 3.7), (1.3, 0.3, 3.1),
        (1.3, 0.55, 2.1), (0.8, 0.6, 1.2)),
        holds=((0.46, 0.39), (0.6, 0.54), (0.79, 0.71)), open=0.6, flare=(1.1, 1.1, 1.1), dye=(-0.06, 0.0, 0.0),
    )
    above = dict(
        body=(leaning(0, -0.1, -0.05, 0.12, hood=TURNED), leaning(1, -0.15, -0.1, 0.1), leaning(2, 0.0, 0.0, 0.05)),
        rope=((-0.2, 0.1, 6.0), (-1.0, 0.2, 6.0), (-1.55, 0.3, 5.4), (-1.35, 0.4, 4.6), (-0.6, 0.3, 4.0), (0.2, 0.3, 3.5), (0.95, 0.4, 2.9),
        (1.1, 0.6, 2.0), (0.8, 0.6, 1.2)),
        holds=((0.4, 0.33), (0.58, 0.51), (0.77, 0.69)), open=0.8, flare=(1.2, 1.2, 1.2), dye=(0.0, 0.0, 0.0),
    )
    down = dict(
        body=(leaning(0, -0.42, -0.25, -0.1, hood=TURNED), leaning(1, -0.5, -0.35, -0.25), leaning(2, -0.4, -0.2, -0.15)),
        rope=((-3.0, 0.5, 4.5), (-2.75, 0.5, 4.15), (-2.35, 0.5, 3.65), (-1.8, 0.5, 3.3), (-0.95, 0.4, 3.2), (-0.1, 0.4, 3.1), (0.75, 0.45, 2.6),
        (1.05, 0.6, 1.85), (0.8, 0.6, 1.2)),
        holds=((0.41, 0.33), (0.58, 0.51), (0.77, 0.69)), open=0.9, flare=(1.25, 1.25, 1.25), dye=(0.05, 0.0, 0.0),
    )
    land = dict(
        body=(leaning(0, -0.55, -0.4, -0.22, hood=TURNED), leaning(1, -0.72, -0.5, -0.45), leaning(2, -0.6, -0.3, -0.3)),
        rope=((-2.95, 0.7, 1.62), (-2.86, 0.7, 2.3), (-2.62, 0.7, 2.75), (-2.0, 0.6, 2.85), (-1.1, 0.5, 2.8), (-0.2, 0.5, 2.75), (0.7, 0.5, 2.35),
        (1.0, 0.6, 1.75), (0.8, 0.6, 1.2)),
        holds=((0.41, 0.33), (0.58, 0.51), (0.77, 0.69)), open=1.0, flare=(1.25, 1.25, 1.25), dye=(0.09, 0.03, 0.05),
    )
    low = {**land, "rope": ((-3.02, 0.9, 0.95), (-2.95, 0.85, 1.6), (-2.7, 0.8, 2.15), (-2.0, 0.65, 2.45), (-1.1, 0.5, 2.5), (-0.2, 0.5, 2.5),
        (0.7, 0.5, 2.2), (1.0, 0.6, 1.7), (0.8, 0.6, 1.2)),
           "open": 0.8, "flare": (1.05, 1.05, 1.05)}
    haul = dict(
        body=(leaning(0, 0.05, 0.1, 0.0), leaning(1, 0.1, 0.1, 0.0), leaning(2, 0.18, 0.05, 0.0)),
        rope=((-1.9, 0.7, 1.7), (-1.9, 0.6, 2.1), (-1.6, 0.4, 2.5), (-0.9, 0.3, 2.5), (-0.05, 0.1, 3.0), (0.72, 0.25, 2.4), (1.35, 0.3, 2.4),
        (1.2, 0.6, 1.75), (0.8, 0.6, 1.2)),
        holds=((0.33, 0.24), (0.545, 0.46), (0.79, 0.7)), open=0.25, dye=(-0.05, 0.0, 0.05),
    )
    first, second = min(max((i - 1.5) / 6, 0), 1), min(max((i - 6.6) / 6, 0), 1)
    return act(
        i, [(0, {}), (2, heave), (4, back), (5.3, above), (6.2, down), (7, land), (8.2, low), (9, low), (11, haul), (13, {})],
        live=min(i, 13 - i), whirl=i / 13 % 1, drip=i / 13 % 1, steam=breath(i / 13 % 1),
        splash=((-0.6, -0.2, 1.3, first, 1.2), (-2.2, -1.0, 1.6, second, 0.9)),
    )


TURNED = ((1.36, 0.62, 4.3), (1.34, 1.16, 4.1))  # the hood of the left one when she looks at the hero
SAGGED = (
    (2.75, 0.0, 0.05, 1.2, 1.0, 0.0),
    (2.7, 0.0, 0.5, 1.0, 0.76, 0.0),
    (2.62, 0.0, 1.0, 0.9, 0.64, 0.0),
    (2.46, 0.0, 1.5, 0.84, 0.52, 0.0),
    (2.14, 0.0, 1.95, 0.88, 0.44, 0.0),
    (1.7, 0.0, 2.15, 0.86, 0.36, 0.0),
    (1.3, 0.0, 2.05, 0.6, 0.3, 0.0),
    (1.0, 0.0, 1.9, 0.5, 0.26, 0.0),
    (0.66, 0.0, 1.72, 0.42, 0.18, 0.0),
)
DRAPED = (
    (2.95, 0.0, 0.05, 1.15, 0.9, 0.0),
    (2.82, 0.0, 0.34, 1.05, 0.56, 0.0),
    (2.62, 0.0, 0.8, 0.95, 0.42, 0.0),
    (2.36, 0.0, 1.28, 0.9, 0.34, 0.0),
    (2.0, 0.0, 1.7, 0.9, 0.26, 0.0),
    (1.5, 0.0, 1.76, 0.9, 0.2, 0.0),
    (1.05, 0.0, 1.62, 0.74, 0.18, 0.0),
    (0.6, 0.0, 1.5, 0.54, 0.16, 0.0),
    (0.2, 0.0, 1.44, 0.4, 0.08, 0.0),
)
KNEEL = (  # the tall one, half way down
    (2.6, 0.0, 0.05, 1.3, 1.1, 0.0),
    (2.56, 0.0, 0.7, 1.05, 0.8, 0.0),
    (2.46, 0.0, 1.45, 0.94, 0.66, 0.0),
    (2.2, 0.0, 2.15, 0.9, 0.56, 0.0),
    (1.7, 0.0, 2.75, 1.0, 0.5, 0.0),
    (1.05, 0.0, 3.0, 0.94, 0.42, 0.0),
    (0.45, 0.0, 2.85, 0.62, 0.34, 0.0),
    (0.0, 0.0, 2.55, 0.52, 0.3, 0.0),
    (-0.4, 0.0, 2.15, 0.44, 0.22, 0.0),
)
OVER = (  # and across the whole copper, the hood over its front edge
    (2.75, 0.0, 0.05, 1.25, 0.95, 0.0),
    (2.62, 0.0, 0.5, 1.1, 0.6, 0.0),
    (2.36, 0.0, 1.1, 1.0, 0.46, 0.0),
    (1.94, 0.0, 1.8, 1.0, 0.38, 0.0),
    (1.05, 0.0, 2.06, 1.0, 0.3, 0.0),
    (0.0, 0.0, 1.96, 1.0, 0.25, 0.0),
    (-1.0, 0.0, 1.86, 0.84, 0.23, 0.0),
    (-1.84, 0.0, 1.78, 0.62, 0.2, 0.0),
    (-2.16, 0.0, 1.16, 0.48, 0.1, 0.0),
)
LIMP = ((0, 0, 0), (-0.4, -0.45, 0.12), (-0.85, -0.7, -0.05), (-1.1, -0.78, -0.4), (-1.2, -0.78, -0.85))
FALLEN = (
    ((0, 0, 0), (-0.1, -0.3, 0.05), (-0.16, -0.55, -0.15), (-0.18, -0.62, -0.6), (-0.16, -0.62, -1.0)),
    ((0, 0, 0), (0.3, 0, 0.05), (0.6, 0, -0.2), (0.75, 0, -0.65), (0.85, 0, -1.05)),
    ((0, 0, 0), (0.05, 0.3, 0.05), (0.1, 0.55, -0.2), (0.1, 0.6, -0.6), (0.1, 0.6, -1.0)),
)
GOES = (4.6, 7.0, 2.6)  # when each of them starts to fall: the red one first, the tall one last


def fall(i):
    """One light after the other goes out, and with each the cloth that it held up: the red one, the white one, and last the tall one, across
    them both. The linen that they washed for somebody else is their own."""
    out = dict(body=[], flare=[], grip=[], near=[], far=[], tails=[], lit=[], soul=[])
    for k in range(3):
        a = GOES[k]
        start = {n: START[n][k] for n in out}
        jolt = dict(body=leaning(k, 0.2, 0.3, 0.1), flare=1.35, tails=tuple(blown(t, 0.3, 0.5) for t in SHAWL))
        half = dict(body=KNEEL if k == 1 else SAGGED, flare=1.0, grip=(0.5, 0.5), near=LIMP, far=mirror(LIMP), tails=SHAWL)
        lies = OVER if k == 1 else DRAPED
        down = dict(body=lies, flare=1.0, grip=(0.0, 0.0), near=LIMP, far=mirror(LIMP), tails=FALLEN)
        bump = {**down, "body": tuple((x, y, z + dz, *more) for (x, y, z, *more), dz in zip(lies, (0, 0.05, 0.1, 0.13, 0.14, 0.12, 0.1, 0.08, 0.12)))}
        soul = min(max((i - a) / 6.5, 0.0), 1.0)
        keys = [(0, {}), (1.6, jolt), (a, dict(body=leaning(k, 0.08, 0.15, 0.02), flare=1.1)), (a + 3, half), (a + 5, down), (a + 6, bump),
            (a + 7.5, down), (17, down)]
        one = play(i, start, keys)
        for n in out:
            out[n].append(start[n] if n not in one else one[n])
        out["soul"][k], out["lit"][k] = soul, 1.0 - soul**3 if soul < 1 else 0.0
    loose = dict(rope=((-1.2, 0.9, 1.3), (-1.4, 0.8, 1.75), (-1.2, 0.5, 2.0), (-0.6, 0.35, 1.8), (0.0, 0.1, 2.5), (0.7, 0.5, 1.6), (1.2, 0.7, 1.7),
        (1.3, 0.9, 1.6), (0.9, 0.9, 1.3)), wring=0.0)
    spread = dict(
        rope=((-1.72, 1.3, 0.62), (-1.66, 1.22, 1.15), (-1.5, 1.05, 1.74), (-0.85, 0.7, 1.5), (0.0, 0.5, 1.4), (0.85, 0.7, 1.5), (1.46, 1.08, 1.74),
        (1.62, 1.26, 1.2), (1.68, 1.34, 0.75)), wring=0.0)
    t = min(max((i - 5) / 7, 0.0), 1.0)
    u = min(max((i - 10) / 6, 0.0), 1.0)
    rest = act(i, [(0, {}), (2, {}), (6, loose), (10, spread), (15, spread)])
    fire = float(np.interp(i, (0, 6, 14), (1.0, 1.0, 0.3)))
    return {
        **rest, **{n: tuple(q) for n, q in out.items()}, "live": i, "whirl": min(i, 9) / 15, "drip": 0.0, "fire": fire, "spill": t,
        "dye": (0.04 * math.sin(i * 1.3) * (1 - i / 15), START["dye"][1] * max(1 - i / 4, 0), 0.0),
        "steam": tuple((age, size if age > i / 15 else 0.0) for age, size in breath(i / 15)),
        "splash": ((-0.2, 0.2, 1.4, t, 1.0), (-0.6, -0.5, 1.4, u if u < 1 else 0.0, 1.1)),
    }


STUFFS = {
    **RED,
    **OWN(WHITE, "_white"),
    **OWN(INDIGO, "_blue"),
    **OWN(RED, "_red"),
    "wet_blue": stuff((58, 92, 178), (10, 16, 54), 1.0, 0.48, 0.89),
    "hem_blue": stuff((44, 68, 142), (8, 12, 44), 1.0, 0.5),
    "linen": stuff((252, 204, 112), (104, 60, 18), 1.0, 0.3),
    "stain": stuff((226, 118, 72), (92, 26, 20), 1.0, 0.35, 0.89),
    "blood": stuff((190, 30, 46), (70, 4, 18), 1.0, 0.4),
    "dye": stuff((178, 22, 44), (64, 4, 18), 1.0, 0.25),
}
FOES = {"wraith_boss": dict(make=washers, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), **VIEW, room=(60, 10, 20), stuffs=STUFFS,
    boss=True)}
