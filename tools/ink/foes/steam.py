"""Steam as a pen draws it: a cloud of open paper with a broken outline that curls in on itself, and a few strokes where it is in the shade.

    FACE = facing(yaw=36, raised=8)                      # once, with the numbers of the creature's entry in FOES
    wisp(f, FACE, at, size, age, seed=1)                 # in every pose; a `size` of 0 hides it

A wisp is flat and faces the viewer. `at` is its middle in the frame of the creature and `size` about half its width when it is grown. As `age` goes
from 0 to 1 it swells, turns over, is drawn out into a streak and is gone at 1, so it can loop; hide its first moments inside the pipe it comes
from. It is made of the same solids at every age. `drift` moves a point across the sheet, for the way that steam takes.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from kit import TAU, move, scale, turn, unit, v

LOBES, ARC, CURL = 6, 15, 16  # bulges of the outline, and points along each of them and along the curl it ends in
NONE = 1e-4


def facing(yaw, raised):
    """The frame of the sheet: x to the right, y up, z toward the viewer."""
    e = math.radians(raised)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2] = (1, 0, 0), (0, math.sin(e), math.cos(e)), (0, -math.cos(e), math.sin(e))
    return turn("z", -yaw) @ m


def drift(face, at, right, up):
    return np.array(at, float) + face[:3, 0] * right + face[:3, 1] * up


def ease(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


@functools.lru_cache(maxsize=None)
def form(seed):
    """What sets one cloud apart from the next: where its bulges meet, how far they stand out, which of them end in a long curl."""
    rng = np.random.default_rng(seed + 11)
    share = rng.permutation([1.5, 0.8, 1.15, 0.7, 1.25, 0.9]) + rng.uniform(-0.08, 0.08, LOBES)
    a = np.concatenate([[0], np.cumsum(share)]) / share.sum() * TAU + rng.uniform(0, TAU)
    far = rng.uniform(0.6, 0.78, LOBES)
    return a, far, rng.uniform(0.42, 0.6, LOBES), rng.uniform(0.05, 0.3, LOBES), share / share.max(), rng.permutation(LOBES) / (LOBES - 1)


def stroke(f, path, wide, z):
    """A pen line along a way in the plane, `wide` at every point."""
    p = np.array(path)
    d = np.gradient(p, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
    n = np.stack([-d[:, 1], d[:, 0]], 1) * np.maximum(np.array(wide), NONE)[:, None] / 2
    k = len(p)
    pts = np.column_stack([np.vstack([p - n, p + n]), np.full(2 * k, z)])
    f.add("stroke", pts, [t for i in range(k - 1) for t in ((i, i + 1, i + k), (i + 1, i + k + 1, i + k))])


def band(f, mat, outer, inner, z, part=None):
    k = len(outer)
    pts = np.column_stack([np.vstack([outer, inner]), np.full(2 * k, z)])
    return f.add(mat, pts, [t for i in range(k - 1) for t in ((i, i + 1, i + k), (i + 1, i + k + 1, i + k))], part=part)


def wisp(f, face, at, size, age, seed=0, lean=18.0, pen=0.05):
    """`lean` is the way it is blown, in degrees up from the right, and `pen` the weight of its lines as a length of the creature."""
    a, far, bulge, gap, share, late = form(seed)
    age = min(max(age, 0.0), 1.0)
    shown = size > 0.01 and 0 < age < 1
    grown = size * (0.36 + 0.64 * (1 - (1 - age) ** 2.2))
    # Round while it swells; then the air draws it out into a streak that sways, and it is gone
    old = ease(0.38, 1.0, age)
    flat, long = 0.95 * (1 - old) ** 0.9 + 0.02, 1.05 + 0.6 * old
    pen = pen / max(grown, 0.05) * (0.35 + 0.65 * min(flat * 1.6, 1.0))
    about = 40.0 * (age - 0.3)
    c, s_ = math.cos(math.radians(about)), math.sin(math.radians(about))

    def blown(p):
        """Turned over, drawn out and swaying."""
        p = np.asarray(p) @ np.array([[c, s_], [-s_, c]])
        x, y = p[..., 0], p[..., 1]
        # The tail thins out before the head
        thin = flat * (1 - old * 0.55 * np.clip(0.5 - x * 0.6, 0, 1))
        return np.stack([x * long + 0.25 * old, y * thin + 0.2 * old * np.sin(x * 2.6 + 1.2 + late[0] * 3 + age * 2)], -1)

    m = move(*at) @ face @ turn("z", lean * (0.4 + 0.6 * old)) @ scale(grown if shown else NONE)
    sun = math.radians(125 - about)
    # Lit as if it hung far above the creature, or it would turn dark wherever something stands before the sun
    with f.named("steam"), f.passing(m, lit=move(0, 0, 60) @ f.at @ m):
        part = None
        for i in range(LOBES):
            b0, b1 = a[i], a[i + 1]
            c0, c1 = v(math.cos(b0), math.sin(b0)) * far[i], v(math.cos(b1), math.sin(b1)) * far[(i + 1) % LOBES]
            chord = np.linalg.norm(c1 - c0)
            along = (c1 - c0) / chord
            out = v(along[1], -along[0])
            # The bulge is the arc of a circle on the line between two notches; it breathes a little while the cloud lives
            high = chord * bulge[i] * (0.9 + 0.22 * math.sin(age * 4 + late[i] * 6))
            r = (chord * chord / 4 + high * high) / (2 * high)
            mid = (c0 + c1) / 2 + out * (high - r)
            q0 = math.atan2(*(c0 - mid)[::-1])
            q1 = q0 + (math.atan2(*(c1 - mid)[::-1]) - q0) % TAU
            s = np.linspace(0, 1, ARC)
            on = lambda t, k=1.0: mid + np.stack([np.cos(q0 + (q1 - q0) * t), np.sin(q0 + (q1 - q0) * t)], 1) * r * k
            arc = on(s)
            part = band(f, "vapour", blown(arc), blown(arc * 0), 0.0, part)
            # In the shade: a thin wash and two strokes that follow the edge
            low = max(0.0, -math.cos((b0 + b1) / 2 - sun))
            band(f, "vapour2", blown(arc), blown(arc * (1 - 0.3 * low * np.sin(np.pi * s) ** 0.7)[:, None]), 0.012)
            t = np.linspace(0, 1, 8)
            for k, inset in enumerate((0.2, 0.34)):
                stroke(f, blown(on(0.34 + 0.1 * k + (0.42 - 0.12 * k) * t, 1 - inset)), pen * 0.62 * np.sin(np.pi * t) ** 0.6 * (low > 0.35) * (1 - old), 0.03)
            # The outline breaks off where the light falls, runs along the bulge and curls into the cloud
            turns = (4.3 if share[i] > 0.72 else 1.5) * (1 - 0.5 * old)
            line = on(np.linspace(gap[i] * (0.5 + 0.8 * (1 - low)), 1, ARC), 1 - 0.42 * pen / r)
            step = turns / CURL
            tip, head = line[-1], q1 + math.pi / 2
            curl = []
            for x in np.linspace(0, 1, CURL + 1)[1:]:
                head += step
                tip = tip + v(math.cos(head), math.sin(head)) * step * r * (0.62 * (1 - x) + 0.14)
                curl.append(tip)
            path = blown(np.vstack([line, curl]))
            u = np.linspace(0, 1, len(path))
            stroke(f, path, pen * (0.62 + 0.75 * low) * np.minimum(u * 7, 1) ** 0.7 * np.minimum((1 - u) * 2.6, 1) ** 0.8, 0.045)
