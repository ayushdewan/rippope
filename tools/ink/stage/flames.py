"""The fire of the sconces: sixteen frames that run in a loop. Every lick is a function of the time in the loop, which comes round to
where it began, so there is no jump. Four sheets of flame lie one before the other, from red at the edge to pale gold at the heart.

One is 100 dots of the finished picture, which is 90 by 120 with the foot of the fire 5 above the lower edge, as in tools/build_props.py.
"""
import numpy as np
from shapely import affinity
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from model import Model, level_view

FRAMES, WIDTH, HEIGHT = 16, 90, 120
FOOT, TALL = 5, 100
SHEETS = ("fire_red", "fire_orange", "fire_gold", "fire_pale")
APART = 4.0
TURN = 2 * np.pi


def spine(h, t):
    """How far the middle of the fire has swayed at height h. The foot stays in the basket."""
    return 10.0 * h ** 1.5 * np.sin(TURN * (0.85 * h - t)) + 3.2 * h ** 1.2 * np.sin(TURN * (1.7 * h - 2 * t) + 0.8)


def body(t, k):
    """Sheet k of the main flame, 0 the largest."""
    tall = TALL * (0.93, 0.70, 0.50, 0.29)[k] * (1 + 0.05 * np.sin(TURN * t + k) + 0.03 * np.sin(2 * TURN * t + 1 + 2 * k))
    wide = (26.5, 19.5, 13.0, 7.0)[k]
    foot = (0, 3.5, 7.0, 11.0)[k]
    h = np.linspace(0, 1, 44)
    # Round at the foot, widest at a quarter, hollow above and drawn out to a point.
    form = np.where(h < 0.24, np.sin(np.clip(h / 0.24, 0, 1) * np.pi / 2) ** 0.62, (np.clip(1 - (h - 0.24) / 0.76, 0, 1)) ** 1.45)
    edges = []
    for s in (-1, 1):
        # Bulges climb the two sides by turns.
        swell = 1 + (0.20 * np.sin(TURN * (1.5 * h - t) + (0 if s > 0 else 2.6) + k) + 0.10 * np.sin(TURN * (2.6 * h - 2 * t) + s + k)) * np.clip(h * 3, 0, 1)
        x = spine(h * tall / TALL, t) + s * wide * form * swell
        edges.append(np.stack([x, foot + h * (tall - foot)], 1))
    return Polygon(np.concatenate([edges[1], edges[0][::-1]])).buffer(0)


def lick(age, s, k, t):
    """A tongue that grows out of the side of the fire, climbs, curls inward and is gone. Its age runs from 0 to 1."""
    size = np.sin(np.pi * age) ** 0.8
    if size < 0.12 or k > 2:
        return None
    low = TALL * (0.10 + 0.36 * age)
    mid = spine(low / TALL, t)
    reach = (25.0 - 8 * age, 17.0 - 6 * age, 9.5 - 4 * age)[k]
    long = (31, 21, 13)[k] * (0.45 + 0.55 * size)
    # From within the fire outward, then up and back in.
    path = [np.array([mid + s * 2, low - 7]), np.array([mid + s * (reach * 0.55 + 9 * size), low - 5]), np.array([mid + s * (reach * 0.80 + 9 * size), low + long * 0.55]), np.array([mid + s * (reach * 0.72 + 3 * size - 4 * age), low + long])]
    q = np.linspace(0, 1, 20)[:, None]
    p = (1 - q) ** 3 * path[0] + 3 * (1 - q) ** 2 * q * path[1] + 3 * (1 - q) * q * q * path[2] + q ** 3 * path[3]
    way = np.gradient(p, axis=0)
    way /= np.linalg.norm(way, axis=1)[:, None]
    side = np.stack([-way[:, 1], way[:, 0]], 1) * ((8.0, 5.6, 3.4)[k] * (0.4 + 0.6 * size) * (1 - q ** 1.7))
    return Polygon(np.concatenate([p + side, (p - side)[::-1]])).buffer(0)


def spark(age, t, k, side):
    """A scrap that breaks from the tip and burns out above it."""
    size = np.sin(np.pi * age) * (5.2, 2.8, 0, 0)[k]
    if size < 1.7:
        return None
    y = TALL * (0.74 + 0.30 * age)
    x = spine(y / TALL, t) + side * (5 + 6 * age)
    drop = affinity.scale(Point(0, 0).buffer(size), 0.62, 1.55)
    return affinity.translate(affinity.rotate(drop, -side * 14), x, y)


def frame(t):
    sheets = []
    for k in range(4):
        parts = [body(t, k)]
        for s, off in ((-1, 0.0), (1, 0.5), (-1, 0.62), (1, 0.12)):
            parts.append(lick((t + off) % 1.0, s, k, t))
        sheet = unary_union([p for p in parts if p is not None]).buffer(-0.7).buffer(1.2).buffer(-0.5)
        loose = [spark((t + off) % 1.0, t, k, s) for off, s in ((0.30, 1), (0.80, -1))]
        # Drawn out to points again, which the rounding above took off.
        sheets.append((sheet, [p for p in loose if p is not None]))
    return sheets


def build():
    m = Model()
    for n in range(FRAMES):
        for k, (sheet, loose) in enumerate(frame(n / FRAMES)):
            for shape in [sheet, *loose]:
                shape = affinity.scale(shape, 0.01, 0.01, origin=(0, 0))
                m.slab(shape.simplify(0.0015), (n * APART, -0.06 * k, 0), (1, 0, 0), (0, 0, 1), 0.02, f"Fire{k}", SHEETS[k])
    return m


def write(folder):
    # The eye is far away, so the sheets do not shift against each other.
    focal = 4000.0
    horizon = HEIGHT - FOOT
    views = [level_view(f"flame{n:02d}", WIDTH, HEIGHT, (n * APART, -focal / 100, 0.0), focal, horizon) for n in range(FRAMES)]
    build().write(folder, views, shines=SHEETS, lights=[("SUN", 0, -5, 5, 0.3, 0.8, -0.5, 1, 1, 1, 2.65, 0.1)])


if __name__ == "__main__":
    import sys
    write(sys.argv[1])
