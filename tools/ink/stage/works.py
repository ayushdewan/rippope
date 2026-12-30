"""The works around the hall: pulleys and belts under the vault, pipes beside the pillars and two wheels standing in
the dark of the arch. All of it is still and faint, because the machines that move are the enemies in front of it."""
import numpy as np
from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union


def wheel(teeth, r, hub, spokes, turn=0.0, rim=0.16):
    """The outline of a toothed wheel, `r` to the middle of its teeth."""
    step = 2 * np.pi / teeth
    deep = 0.62 * step * r
    ring = []
    for i in range(teeth):
        for a, h in ((-0.30, -1), (-0.17, 1), (0.17, 1), (0.30, -1)):
            q = (i + a) * step + turn
            ring.append(((r + h * deep / 2) * np.cos(q), (r + h * deep / 2) * np.sin(q)))
    inside = r - deep / 2 - rim * r
    arms = [affinity.rotate(Polygon([(0, -0.085 * r), (inside * 1.05, -0.05 * r), (inside * 1.05, 0.05 * r), (0, 0.085 * r)]), np.degrees(turn) + k * 360 / spokes, origin=(0, 0)) for k in range(spokes)]
    return unary_union([Polygon(ring).difference(Point(0, 0).buffer(inside, 32)), *arms, Point(0, 0).buffer(hub, 16)]).difference(Point(0, 0).buffer(hub * 0.36, 12))


def belts(m):
    """Three pulleys on the wall high up, with a belt from each to the next."""
    at = [(-1.42, 4.20, 0.30), (0.10, 4.34, 0.17), (1.38, 4.22, 0.25)]
    for x, z, r in at:
        m.slab(wheel_plain(r), (x, -0.22, z), (1, 0, 0), (0, 0, 1), 0.10, "WorksPulley", "works_wood")
        m.rod((x, -0.32, z), (x, 0.0, z), 0.045, "WorksShaft", "works_iron", sides=10)
        m.slab(Polygon([(-0.09, -0.16), (0.09, -0.16), (0.09, 0.16), (-0.09, 0.16)]), (x, -0.08, z), (1, 0, 0), (0, 0, 1), 0.06, "WorksShaft", "works_iron")
    for (x0, z0, r0), (x1, z1, r1), front in ((at[0], at[1], -0.245), (at[1], at[2], -0.205)):
        # The two straight runs of an open belt touch both pulleys.
        way = np.array([x1 - x0, z1 - z0])
        far = np.linalg.norm(way)
        lean = np.arctan2(way[1], way[0])
        for s in (-1, 1):
            q = lean + s * np.arccos((r0 - r1) / far)
            out = np.array([np.cos(q), np.sin(q)])
            a, b = np.array([x0, z0]) + out * r0, np.array([x1, z1]) + out * r1
            m.slab(Polygon([a, b, b + out * 0.028, a + out * 0.028]), (0, front, 0), (1, 0, 0), (0, 0, 1), 0.07, "WorksBelt", "works_belt")


def wheel_plain(r):
    """A flat pulley with five arms."""
    arms = [affinity.rotate(box(0, -0.07 * r, r * 0.9, 0.07 * r), 20 + k * 72, origin=(0, 0)) for k in range(5)]
    return unary_union([Point(0, 0).buffer(r, 32).difference(Point(0, 0).buffer(r * 0.78, 32)), Point(0, 0).buffer(r * 0.26, 16), *arms])


def pipes(m):
    for s in (-1, 1):
        for x, r, y in ((3.13, 0.070, -0.14), (2.94, 0.038, -0.11)):
            top = 5.2
            m.rod((s * x, y, 0.0), (s * x, y, top), r, "WorksPipe", "works_pipe", sides=14)
            for z in ((0.62, 1.94, 3.30) if r > 0.05 else (1.20, 2.90)):
                m.turned((s * x, y, z), (0, 0, 1), [(0, r * 1.45), (0.035, r * 1.55), (0.075, r * 1.45)], "WorksPipe", "works_iron", sides=14)
    # One valve, on the left, where nobody stands before it.
    ring = np.linspace(0, 2 * np.pi, 25)
    m.tube([(-3.13 + 0.11 * np.cos(q), -0.36, 2.62 + 0.11 * np.sin(q)) for q in ring], 0.014, "WorksValve", "works_iron", sides=6)
    m.rod((-3.13, -0.14, 2.62), (-3.13, -0.38, 2.62), 0.020, "WorksValve", "works_iron", sides=8)


def wheels(m):
    r0, r1, teeth0, teeth1 = 0.92, 0.46, 32, 16
    a = np.radians(38)
    middle = np.array([-0.24, 1.36])
    other = middle + (r0 + r1) * np.array([np.cos(a), np.sin(a)])
    for at, r, teeth, hub, arms, turn, y in ((middle, r0, teeth0, 0.15, 6, a, 1.30), (other, r1, teeth1, 0.10, 5, a + np.pi + np.pi / teeth1, 1.30)):
        m.slab(wheel(teeth, r, hub, arms, turn), (at[0], y, at[1]), (1, 0, 0), (0, 0, 1), 0.10, "WorksWheel", "works_wheel")
        m.rod((at[0], y - 0.12, at[1]), (at[0], y + 0.5, at[1]), hub * 0.38, "WorksWheel", "works_iron", sides=10)


def add(m):
    belts(m)
    pipes(m)
    wheels(m)
