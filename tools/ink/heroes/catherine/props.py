"""What Catherine throws and what comes out of her book, painted anew after her pictures: gears of fire that can turn, flames, pages, smoke.
Every prop stands in the middle of a 688x1024 sheet, (344, 512), so that the puppet can put it anywhere."""
import math

import cv2
import numpy as np

W, H = 688, 1024
MID = (344.0, 512.0)
Z = 4  # paint this much larger, then shrink
INK = (22, 12, 9)
TEETH = 10


class Sheet:
    """A canvas with straight alpha, painted in layers."""

    def __init__(self, r=150):
        self.r = r
        self.rgb = np.zeros((2 * r * Z, 2 * r * Z, 3), np.float32)
        self.a = np.zeros((2 * r * Z, 2 * r * Z), np.float32)

    def mask(self, pts):
        m = np.zeros(self.a.shape, np.uint8)
        cv2.fillPoly(m, [np.round((np.asarray(pts, np.float32) + self.r) * Z * 8).astype(np.int32)], 255, cv2.LINE_AA, 3)
        return m.astype(np.float32) / 255

    def lay(self, m, color):
        ys, xs = np.where(m.any(1))[0], np.where(m.any(0))[0]
        if not len(ys):
            return
        here = np.s_[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]
        k, old = m[here][..., None], self.a[here][..., None]
        a = k + old * (1 - k)
        self.rgb[here] = (np.asarray(color, np.float32) * k + self.rgb[here] * old * (1 - k)) / np.maximum(a, 1e-4)
        self.a[here] = a[..., 0]

    def fill(self, pts, color):
        self.lay(self.mask(pts), color)

    def line(self, pts, width, color=INK, closed=False):
        m = np.zeros(self.a.shape, np.uint8)
        p = np.round((np.asarray(pts, np.float32) + self.r) * Z * 8).astype(np.int32)
        cv2.polylines(m, [p], closed, 255, max(1, round(width * Z)), cv2.LINE_AA, 3)
        self.lay(m.astype(np.float32) / 255, color)

    def pen(self, pts, wide, color=INK):
        """A line that swells in the middle and ends in points."""
        p = np.asarray(pts, np.float32)
        t = np.gradient(p, axis=0)
        n = np.stack([-t[:, 1], t[:, 0]], 1) / np.maximum(np.linalg.norm(t, axis=1), 1e-5)[:, None]
        w = np.sin(np.linspace(0.02, math.pi - 0.02, len(p)))[:, None] * wide / 2
        self.fill(np.concatenate([p + n * w, (p - n * w)[::-1]]), color)

    def sheet(self, at=MID):
        n = 2 * self.r
        a = cv2.resize(self.a, (n, n), interpolation=cv2.INTER_AREA)
        c = cv2.resize(self.rgb * self.a[..., None], (n, n), interpolation=cv2.INTER_AREA) / np.maximum(a, 1e-4)[..., None]
        out = np.zeros((H, W, 4), np.float32)
        x, y = round(at[0] - self.r), round(at[1] - self.r)
        out[y:y + n, x:x + n, :3], out[y:y + n, x:x + n, 3] = c, a * 255
        return out


def curve(*p, n=24):
    """A smooth line through places."""
    p = np.asarray(p, np.float32)
    q = np.concatenate([p[:1] * 2 - p[1:2], p, p[-1:] * 2 - p[-2:-1]])
    out = []
    for i in range(1, len(q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * q[i] + (q[i + 1] - q[i - 1]) * t + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * t * t
                              + (3 * q[i] - q[i - 1] - 3 * q[i + 1] + q[i + 2]) * t ** 3))
    return np.array([*out, p[-1]], np.float32)


def gear(turn=0.0, flat=0.62, lean=-20.0, radius=100.0, mark="++", dead=False, blur=False):
    """A saw-toothed gear of fire seen aslant: `turn` degrees of its own spin, `flat` how round it looks, `lean` the slope of its long axis.
    The hub with the mark does not spin. `dead` is one that has gone out."""
    s = Sheet()
    cl, sl = math.cos(math.radians(lean)), math.sin(math.radians(lean))

    def see(p):
        p = np.asarray(p, np.float32) * radius
        x, y = p[..., 0], p[..., 1] * flat
        return np.stack([x * cl - y * sl, x * sl + y * cl], -1)

    def at(a, r):
        a = np.radians(np.asarray(a, np.float32))
        return np.stack([np.cos(a) * r, np.sin(a) * r], -1)

    ring = lambda r: see(at(np.linspace(0, 360, 97)[:-1], r))  # noqa: E731
    fire = [(140, 28, 10), (214, 60, 12), (240, 116, 16), (255, 184, 44), (255, 238, 150)]
    if dead:
        fire = [(44, 32, 28), (74, 56, 48), (96, 76, 64), (112, 92, 78), (128, 108, 92)]
    if blur:
        # Spun too fast to see teeth: long streaks of fire with ragged ends.
        s.fill(ring(0.80), fire[1])
        for i in range(15):
            a0, long = turn + i * 24 + 9 * math.sin(i * 2.1), 58 + 22 * math.sin(i * 3.7)
            t = np.linspace(0, 1, 24)
            out = see(at(a0 - long * t, 0.70 + 0.30 * t ** 0.7))
            inn = see(at(a0 - long * t, 0.70 + 0.30 * t ** 0.7 - 0.17 * (1 - t) ** 0.6))
            s.fill(np.concatenate([out, inn[::-1]]), fire[1 + i % 3])
        for i in range(8):
            a0 = turn + i * 45 + 13 * math.sin(i * 2.1)
            s.pen(see(at(np.linspace(a0, a0 - 52, 20), 0.70 + 0.12 * ((i * 5) % 8) / 8)), 0.045 * radius, fire[4] if i % 2 else fire[0])
    else:
        step = 360 / TEETH
        for part in ("line", "deep", "body", "core", "edge"):
            for i in range(TEETH):
                a = turn + i * step
                # A claw: the back runs out in a long bow, the belly returns in a hook.
                back = curve(*[at(a + d, r) for d, r in ((33, 0.54), (23, 0.78), (5, 0.95), (-22, 1.06))])
                belly = curve(*[at(a + d, r) for d, r in ((-22, 1.06), (-6, 0.87), (0, 0.74), (-3, 0.54))])
                claw = see(np.concatenate([back, belly]))
                mid = see(at(a + 11, 0.72))
                if part == "line":
                    s.line(claw, 0.055 * radius, INK, True)
                elif part == "deep":
                    s.fill(claw, fire[1])
                elif part == "body":
                    s.fill(mid + (claw - mid) * np.array([0.80, 0.80], np.float32), fire[2])
                elif part == "core":
                    s.fill(mid + (claw - mid) * np.array([0.56, 0.56], np.float32), fire[3])
                else:
                    s.pen(see(curve(*[at(a + d, r) for d, r in ((24, 0.72), (15, 0.84), (1, 0.925), (-14, 0.985))])), 0.05 * radius, fire[4])
        s.fill(ring(0.63), fire[0])
        s.fill(ring(0.61), fire[1])
    iron, gold, hub = ((92, 52, 34), (214, 150, 52), (58, 28, 20)) if not dead else ((70, 58, 52), (112, 96, 84), (40, 30, 28))
    s.fill(ring(0.585) + np.array([0, 0.035 * radius]), INK)
    s.fill(ring(0.57), INK)
    s.fill(ring(0.55), gold)
    s.fill(ring(0.525), iron)
    for i in range(16):
        c = see(at(turn + i * 22.5 + 11, 0.47))
        e = np.stack([np.cos(np.linspace(0, 6.2, 14)), np.sin(np.linspace(0, 6.2, 14))], -1) * radius
        s.fill(c + e * 0.034, INK)
        s.fill(c + e * 0.024, (255, 222, 120) if not dead else (134, 118, 104))
    s.fill(ring(0.43), gold)
    s.fill(ring(0.41), INK)
    s.fill(ring(0.385), hub)
    if not dead:
        glow = cv2.GaussianBlur(s.mask(ring(0.30)), (0, 0), 0.07 * radius * Z)
        s.lay(glow * 0.55 * s.mask(ring(0.385)), (210, 84, 16))
    marks = {"++": [[(-0.19, x, y) for x, y in ((-1, 0), (1, 0))], [(-0.19, 0, -1), (-0.19, 0, 1)], [(0.19, -1, 0), (0.19, 1, 0)], [(0.19, 0, -1), (0.19, 0, 1)]],
             "*": [[(0, math.cos(t), math.sin(t)), (0, -math.cos(t), -math.sin(t))] for t in (0.52, 1.57, 2.62)]}[mark]
    for wide, color in ((0.15, (246, 104, 14)), (0.085, (255, 226, 120))) if not dead else ((0.085, (96, 82, 74)),):
        for bar in marks:
            s.line(see([(c + 0.115 * x, 0.115 * y * 1.35) for c, x, y in bar]), wide * radius, color)
    return s.sheet()


def whirl(phase, flat=0.62, lean=-20.0, radius=100.0):
    """Sparks torn off a gear: streaks that run round it, the same again after a third of a turn. `phase` runs from 0 to 1 and closes."""
    s = Sheet()
    cl, sl = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    for i in range(3):
        for start, long, r, wide, color in ((0, 34, 1.24, 7.0, (240, 116, 16)), (3, 24, 1.235, 3.6, (255, 206, 80)), (46, 20, 1.38, 5.0, (244, 140, 24)), (74, 12, 1.20, 4.5, (255, 190, 60)), (92, 9, 1.42, 4.0, (255, 176, 40))):
            a = np.radians(np.linspace(start, start - long, 18) + 120 * (i + phase) + 9 * i)
            grow = r + 0.10 * np.linspace(0, 1, 18)
            x, y = np.cos(a) * grow * radius, np.sin(a) * grow * radius * flat
            s.pen(np.stack([x * cl - y * sl, x * sl + y * cl], -1), wide, color)
    return s.sheet()


def puff(age):
    """A curl of smoke, `age` from 0 to 1: it grows, opens and thins out."""
    s = Sheet(80)
    r = 16 + 26 * age
    lumps = [(-0.55, 0.15, 0.62), (0.1, -0.35, 0.74), (0.62, 0.1, 0.55), (0.05, 0.35, 0.66)]
    e = np.stack([np.cos(np.linspace(0, 2 * math.pi, 40)), np.sin(np.linspace(0, 2 * math.pi, 40))], -1)
    for x, y, k in lumps:
        s.fill(e * r * k * 1.10 + np.array([x, y]) * r, INK)
    for x, y, k in lumps:
        s.fill(e * (r * k * 1.10 - 3.2) + np.array([x, y]) * r, (150, 138, 126))
    for x, y, k in lumps:
        s.fill(e * r * k * 0.72 + np.array([x - 0.12, y - 0.16]) * r, (196, 184, 168))
    t = np.linspace(0.3, 4.6, 40)
    s.pen(np.stack([np.cos(t), np.sin(t)], -1) * (r * 0.42 * (1 - t / 9))[:, None], 3.0)
    out = s.sheet()
    out[..., 3] *= 1 - 0.25 * age
    return out


def flame(phase, tall=88.0, wide=44.0):
    """Fire that stands on its lower end in the middle of the sheet. `phase` runs from 0 to 1 and closes."""
    s = Sheet(110)
    w = 2 * math.pi * phase

    def tongue(x, h, b, late):
        lean = math.sin(w + late) * 0.22
        left, right = [], []
        for i in range(24):
            u = i / 23
            m = x + lean * h * u * u + math.sin(w * 1 + late + u * 4.2) * b * 0.30 * u
            half = b * (1 - u) ** 0.8 * (0.55 + 1.5 * u * (1 - u) + 0.45 * (1 - u))
            left.append((m - half, -h * u))
            right.append((m + half, -h * u))
        return np.array(left + right[::-1], np.float32)

    parts = [(-0.95, 0.46, 0.30, 2.3), (0.95, 0.52, 0.30, 5.0), (-0.48, 0.74, 0.40, 1.1), (0.50, 0.66, 0.40, 3.4), (0.05, 1.0, 0.50, 0.0)]
    parts = [(x * wide, h * tall * (1 + 0.12 * math.sin(w + 2 * late)), b * wide, late) for x, h, b, late in parts]
    for p in parts:
        s.line(tongue(*p), 4.0, (120, 26, 8), True)
    for k, color in ((1.0, (226, 84, 14)), (0.74, (252, 158, 26)), (0.46, (255, 226, 110))):
        for x, h, b, late in parts:
            s.fill(tongue(x, h * (0.35 + 0.65 * k), b * k, late), color)
    return s.sheet()


def page(u):
    """One leaf of the open book on its way from the right side to the left, `u` from 0 to 1. It hangs on the fold, the middle of the sheet."""
    s = Sheet(110)
    # The leaf lies along the pages of the painting at both ends: right (70, -38), left (-76, -42).
    a = math.radians(-28 - 124 * u)
    tip = np.array([math.cos(a) * 82, math.sin(a) * 72])
    bow = math.sin(math.pi * u)
    side = np.array([-tip[1], tip[0]]) / np.linalg.norm(tip)
    low = curve((0, 0), tip * 0.5 - side * (9 + 5 * bow), tip)
    up = np.array([3.0, -30.0 - 6 * bow])
    high = low + up * np.linspace(0.45, 1.0, len(low))[:, None]
    leaf = np.concatenate([low, high[::-1]])
    s.line(leaf, 3.6, INK, True)
    s.fill(leaf, (255, 226, 138))
    s.fill(np.concatenate([low, (low + (high - low) * 0.45)[::-1]]), (255, 190, 78))
    for k in (0.28, 0.5, 0.72):
        q = low + (high - low) * k
        s.pen(q[6:-6], 1.8, (170, 96, 30))
    return s.sheet()
