"""The Night Porter: a tun of porter, and the porter of the night. The great cask stands on two short legs in a hall porter's livery; the lid of its
man-hole is his cap, the tap his red nose, the foam of what he looks after his moustache, a bent ladder his watch chain, and the bung his navel.
He sleeps on his feet. When the bung goes he runs empty, the hoops spring, and the staves open like a flower, with him in bed in the middle.

Every stave is a board of its own that knows its way as a cask and as a petal (`way`). The six in front are cut at the bilge hoop: the upper
halves stay together as a `panel` that has the face on it. All that is on the cask is bent with it (`flex`), and lies on it like a sheet round a
barrel (`wrap`).
"""

from __future__ import annotations

import math

import numpy as np

from bell import STROKES
from bestiary import UPRIGHT
from diver import at, bent, glove, sleeve
from kit import LETTERS, TAU, about, aim, curve, move, scale, stuff, turn, unit, v
from steam import facing, wisp
from still import play, through
from wraith import Wash, grid, spline

# The sheet is the plane of x and z here: x goes to the right as seen, -y comes toward the viewer.
VIEW = dict(yaw=0, raised=8)
SHEET = facing(**VIEW)
NONE = 1e-5

HIGH = 3.4  # of the cask
SLOPE = math.radians(25)  # how far its staves lean out at the foot, and in at the top
MOUTH = 1.2  # its radius at both ends
BOARDS, FRONT = 22, 6  # staves, and how many of them carry the face
CUT = 0.415  # how far up those are cut

REST = dict(
    base=(0.12, 0.45, 0.84),  # the middle of the bottom of the cask
    pan=66.0,  # which way he looks: from the hero toward the viewer
    lean=3.0,  # forward
    roll=0.0,
    bend=5.0,  # degrees that the cask is bowed, forward
    gut=0.0,  # how far the belly goes ahead of the rest
    swell=0.0,  # how much wider it is than it was built
    tall=1.0,
    # Eyes: how far shut (his right, his left), where he looks, how far the brows are up and how angry they are
    lids=(0.4, 0.44),
    glance=(-0.35, -0.2),
    brow=(0.0, 4.0),
    mouth=0.0,
    curl=0.0,  # how far the ends of the moustache are up
    puff=0.0,  # and how far it is blown away from the mouth
    tap=0.0,  # turn of the key of the tap
    drip=0.0,  # 0..1: growing at the nose, falling, splashing
    cap=(0.0, 0.0, 0.0),  # how high it hops, degrees that it is tipped forward, and how far it has slid forward
    # Hands, in the room: where, and which way the wrist is; how far closed
    right=(-2.16, 0.3, 2.3),
    left=(2.06, -0.95, 1.78),
    wrists=((0.35, 0.1, 0.9), (-0.25, 0.2, 0.95)),
    grip=(1.0, 1.0),
    limp=0.0,  # how far the shoulders have come off the cask, onto the panel
    lamp=(0.0, 0.0),  # degrees that the lantern swings to the hero, and toward the viewer
    lit=1.0,
    keys=0.0,
    # Where lantern, keys and bung are once he has let them go: 0..1 how far that is so, and the place in the room
    lamp_off=(0.0, -1.3, -0.6, 0.45),
    keys_off=(0.0, 1.9, -0.75, 0.5),
    bung_off=(0.0, -2.0, -0.6, 0.2, 0.0),  # and how far it has turned over
    feet=((-0.42, 0.72, 0.0, 76.0), (0.66, 0.1, 0.0, 56.0)),  # and which way they point
    toes=(0.0, 0.0),  # degrees that the boots are lifted at the toe
    # What happens to him in the end
    jet=(0.0, 0.0),  # which part of the way from the bung hole to the floor is under porter
    open=(0.0, 0.0),  # how far the staves are open: those at the sides and behind; those in front
    panel=(0.0, 0.0, 0.0),  # of the face: forward, down, degrees that it lies back
    hoops=((0.0, 0.0, 0.0, 0.0),) * 4,  # degrees that each has sprung open, how far it has fallen, and its two tilts
    pool=0.0,
    foam=0.0,
    flash=0.0,
    live=0.0,  # above 0 the light falls on him as he stands now
)


# ---------------------------------------------------------------------------------------------------------------------
# The cask
# ---------------------------------------------------------------------------------------------------------------------
FINE = np.linspace(0, 1, 97)
LONG = 2 * SLOPE * HIGH / (2 * math.sin(SLOPE))  # of a stave


def way(lean0, lean1, foot=MOUTH, slack=0.0):
    """A stave seen from the side: its distance from the middle and its height at every place of FINE. It leaves the floor `lean0` out of the upright
    and ends `lean1` out of it; `slack` puts the bend toward the tip."""
    a = lean0 + (lean1 - lean0) * FINE ** (1 + slack)
    s, c = np.sin(a) * LONG, np.cos(a) * LONG
    run = lambda q: np.concatenate([[0], np.cumsum((q[1:] + q[:-1]) / 2 * np.diff(FINE))])
    return foot + run(s), run(c)


CASK_R, CASK_Z = way(SLOPE, -SLOPE)


def radius(z):
    return np.interp(z, CASK_Z, CASK_R)


def wrap(q):
    """Lays a sheet round the cask: x along its girth as one reads, from the middle of the face, y up, z out."""
    r = radius(q[:, 1])
    a, r = q[:, 0] / r, r + q[:, 2]
    return np.stack([r * np.cos(a), r * np.sin(a), q[:, 1]], 1)


def flex(p):
    """How the cask gives: it is bowed forward by `bend` from foot to top, and its middle goes out by `swell` and forward by `gut`."""
    h = np.linspace(0, 1, 41)
    a = math.radians(p["bend"]) * h
    run = lambda q: np.concatenate([[0], np.cumsum((q[1:] + q[:-1]) / 2 * np.diff(h))]) * HIGH * p["tall"]
    xs, zs = run(np.sin(a)), run(np.cos(a))

    def go(q):
        t = q[:, 2] / HIGH
        k = np.clip(t, 0, 1)
        tilt = np.interp(k, h, a)
        belly = np.sin(np.pi * k) ** 1.2
        wide = 1 + p["swell"] * belly + (1 - p["tall"]) * 0.5
        x, y = q[:, 0] * wide, q[:, 1] * wide
        past = (t - k) * HIGH
        return np.stack([np.interp(k, h, xs) + x * np.cos(tilt) + past * np.sin(tilt) + p["gut"] * belly, y,
                         np.interp(k, h, zs) - x * np.sin(tilt) + past * np.cos(tilt)], 1)

    return go


def stand(p):
    """The frame of the bottom of the cask: x the way he looks, y to his left, z up."""
    a = math.radians(p["pan"])
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 3] = (-math.cos(a), -math.sin(a), 0), (math.sin(a), -math.cos(a), 0), p["base"]
    return m @ turn("x", p["roll"]) @ turn("y", p["lean"])


def slab(p):
    """What has become of the frame of the cask for all that is on the panel of the face."""
    ahead, down, back = p["panel"]
    z = float(np.interp(CUT, FINE, CASK_Z))
    return move(ahead, 0, -down) @ about((1.4, 0, z), "y", -back)


def noise(n, k):
    return math.sin(n * 12.9898 + k * 4.1) * 43758.5453 % 1.0


def between(a, b, w):
    """The frame `w` of the way from `a` to `b`: its z goes there the short way, and x follows as well as it can."""
    x, z, o = (a[:3, k] * (1 - w) + b[:3, k] * w for k in (0, 2, 3))
    m = np.eye(4)
    m[:3, 2] = unit(z)
    m[:3, 0] = unit(x - m[:3, 2] * m[:3, 2].dot(x))
    m[:3, 1], m[:3, 3] = np.cross(m[:3, 2], m[:3, 0]), o
    return m


STEP = 360 / BOARDS


def stave(p, i):
    """Where a stave is: its frame, with x out of the cask, y across it and z along it, and in that its line. As a cask they stand round the
    bottom. In the end those behind and at the sides lie back in a half circle behind him, the side that has soaked for three hundred years to the
    front, and the six that carried his face fall flat."""
    a = (i - (FRONT - 1) / 2) * STEP
    if FRONT <= i < BOARDS:
        t = (i - FRONT) / (BOARDS - FRONT - 1)
        fan = math.radians(82 - 164 * t)
        back = math.radians(17 + 33 * math.sin(fan) ** 2)
        late = 0.35 * math.sin(math.pi * t)
        w = min(max(p["open"][0] * (1 + late) - late, 0.0), 1.0)
        z = v(-math.sin(back), math.sin(fan) * math.cos(back), math.cos(fan) * math.cos(back))
        x = unit(v(-1, 0, 0) + z * z[0])
        end = np.eye(4)
        end[:3, 0], end[:3, 1], end[:3, 2], end[:3, 3] = x, np.cross(z, x), z, v(-1.3, 0.42 * math.sin(fan), 0.12)
        end = turn("z", 90 - p["pan"]) @ end  # open to the viewer, wherever he looks
        petal = (math.radians(-6), math.radians(24 + 16 * noise(i, 3)), 0.0)
    else:
        w = p["open"][1]
        end = turn("z", a)
        petal = (math.radians(80), math.radians(92), MOUTH * 0.9)
    line = way(SLOPE + (petal[0] - SLOPE) * w, -SLOPE + (petal[1] + SLOPE) * w, MOUTH + (petal[2] - MOUTH) * w)
    return between(turn("z", a), end, w), np.array(line)


def staves(f, p):
    half = math.tan(math.radians(STEP / 2)) * 0.994
    for i in range(BOARDS):
        tone = ("oak1", "oak2", "oak3")[(i * 5 + i // 4) % 3]
        near = i < FRONT
        for part, (lo, hi) in enumerate(((0.0, CUT), (CUT, 1.0)) if near else ((0.0, 1.0),)):
            u = np.linspace(lo, hi, 13) * (len(FINE) - 1)
            pick = lambda q: np.interp(u, np.arange(len(FINE)), q)
            wide = 2 * half * pick(CASK_R)
            m, line = stave({**p, "open": (0.0, 0.0)} if part else p, i)
            with f.frame(slab(p) if part else np.eye(4), m):
                q = np.stack([pick(line[0]), pick(line[1])], 1)
                d = np.gradient(q, axis=0)
                d /= np.linalg.norm(d, axis=1)[:, None]
                n = np.stack([d[:, 1], -d[:, 0]], 1)  # out of the cask
                flat = lambda o: np.column_stack([(q - n * o)[:, 0], np.zeros(13), (q - n * o)[:, 1]])
                f.ribbon(tone, flat(0.06), wide, 0.12, side=(0, 1, 0))
                f.ribbon("stain", flat(0.128), wide * 0.93, 0.012, side=(0, 1, 0), span=(0.0, 1.0 if part == 0 and near else 0.74))
                if i in (1, 4) and part == 0:
                    for z in (0.77, 1.13):  # his buttons
                        k = float(np.interp(z, CASK_Z, FINE)) * (len(FINE) - 1)
                        k = float(np.interp(k, u, np.arange(13)))
                        o, w = (np.array([np.interp(k, np.arange(13), c[:, j]) for j in (0, 1)]) for c in (q, n))
                        with f.frame(aim((o[0], 0, o[1]), (w[0], 0, w[1])), scale(1 if p["open"][1] < 0.8 else NONE)):  # then he lies on them
                            f.lathe("gilt", [(0.1, 0.0), (0.115, 0.04), (0.08, 0.08), (0.02, 0.1)], 18, crease=80)


HOOPS = ((0.13, 0.19), (0.52, 0.2), (1.42, 0.21), (3.24, 0.16))  # where they sit, and how wide they are


def hoops(f, p):
    """Bands of iron, riveted behind. Sprung, one is a C that is wider than the cask, so it can fall past it."""
    for (z, wide), (gap, down, tx, ty) in zip(HOOPS, p["hoops"]):
        r = float(radius(z)) + 0.035
        k = 1 - gap / 360
        a = np.linspace(-math.pi, math.pi, 57) * k
        with f.frame(move(0, 0, z - down), turn("x", tx), turn("y", ty)):
            f.ribbon("hoop", np.stack([np.cos(a) * r / k, np.sin(a) * r / k, a * 0], 1), wide, 0.07, side=(0, 0, 1))
            for b in (-0.62, 0.62) if z < 3 else ():
                b = b * k * 1.55 / r
                f.rivets("gilt", [(math.cos(b) * (r / k + 0.03), math.sin(b) * (r / k + 0.03), 0)], 0.062, (math.cos(b), math.sin(b), 0))


# ---------------------------------------------------------------------------------------------------------------------
# What he wears on it
# ---------------------------------------------------------------------------------------------------------------------
def pad(f, mat, xs, low, top, out=0.0, bulge=0.0, rows=7, sag=None):
    """Something soft on the sheet, between two outlines above each other, thickest in its middle. `xs` goes up."""
    t = np.linspace(-1, 1, rows)[:, None]
    lift = out + bulge * np.sqrt(np.maximum(1 - t * t, 0))
    low, top = np.asarray(low, float), np.asarray(top, float)
    ys = (low + top) / 2 + (top - low) / 2 * np.sin(t * math.pi / 2)
    thin = np.minimum((top - low) / max(float((top - low).max()), 1e-6) * 1.6, 1.0)
    pts = np.stack([np.broadcast_to(xs, ys.shape), ys, np.broadcast_to(out + (lift - out) * thin, ys.shape)], 2)
    return grid(f, mat, pts, np.linspace(0, 1, rows)[:, None], np.asarray(xs)[None, :], 1.0, seam=False)


def disc(f, mat, x, y, rx, ry, out, n=26):
    a = np.linspace(0, TAU, n + 1)[:-1]
    return f.plate(mat, np.stack([x + rx * np.cos(a), y + ry * np.sin(a)], 1), 0.02, out)


def stroke(f, pts, wide, out, mat="pen"):
    """A line of the pen on the sheet, thin at both ends."""
    p = curve([(*q, 0) for q in pts], 14)[:, :2]
    d = np.gradient(p, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
    n = np.stack([-d[:, 1], d[:, 0]], 1) * (wide / 2 * np.sin(np.linspace(0.12, math.pi - 0.12, 14)) ** 0.6)[:, None]
    f.plate(mat, np.vstack([p + n, (p - n)[::-1]]), 0.012, out)


EYE = 0.38
WIDE = 1.16  # half of the moustache


def eyes(f, p):
    """Two sight glasses in brass with somebody behind them who would like to go to bed."""
    gx, gy = p["glance"]
    up, cross = p["brow"]
    for s, shut in zip((-1, 1), p["lids"]):
        with f.frame(move(s * 0.52, 2.58, 0)):
            t = np.linspace(-1, 1, 19)
            arch = np.sqrt(1 - t * t * 0.9995)
            pad(f, "brass", t * EYE * 1.24, -arch * EYE * 1.24, arch * EYE * 1.24, 0.02, 0.05)
            pad(f, "white", t * EYE, -arch * EYE, arch * EYE, 0.065, 0.07)
            x, y = gx * 0.15, gy * 0.15
            disc(f, "pupil", x, y, 0.155, 0.17, 0.16)
            disc(f, "white", x - 0.05, y + 0.065, 0.045, 0.045, 0.175, 12)
            # The lid comes down heavily; below hangs what comes of a life on the night shift
            edge = EYE * 1.08 * (1 - 2 * min(max(shut, 0.0), 1.0) * 0.93)
            brim = np.minimum(edge - 0.05 * t * t + 0.02 * s * cross / 10 * t, arch * EYE * 1.07 - 0.004)
            brim = np.maximum(brim, -arch * EYE * 0.62)
            pad(f, "lid", t * EYE * 1.09, brim, np.maximum(arch * EYE * 1.12, brim + 0.004), 0.12, 0.09)
            pad(f, "pupil", t * EYE * 1.09, brim - 0.035 - 0.03 * max(shut - 0.8, 0) * 5, brim + 0.02, 0.17, 0.02, 3)
            low = -arch * EYE * 1.1
            pad(f, "lid", t * EYE * 1.12, low - 0.09 * arch, np.maximum(-arch * EYE * 0.72, low), 0.12, 0.05)
            stroke(f, [(-0.28, -0.4), (0.0, -0.53), (0.28, -0.4)], 0.035, 0.1)
        # The peak would keep the brows in the dark
        with f.frame(move(s * 0.52, 3.03 + up, 0), turn("z", s * cross)), f.turning("z", 0, lit=move(0, -0.7, 0.3)):
            t = np.linspace(0, 1, 17)
            xs = np.sort(s * (-0.36 + 0.78 * t))
            u = t if s > 0 else t[::-1]
            mid, h = 0.05 * np.sin(np.pi * u) - 0.09 * u**2, 0.115 * np.sin(np.pi * np.clip(u * 0.86 + 0.12, 0, 1)) ** 0.6
            pad(f, "foam", xs, mid - h - 0.022 * np.abs(np.sin(u * 9)), mid + h + 0.028 * np.abs(np.sin(u * 11 + 1)), 0.05, 0.13)


def moustache(f, p):
    """Foam, and a mouth behind it."""
    t = np.linspace(-1, 1, 17)
    m = p["mouth"]
    arch = np.sqrt(1 - t * t * 0.999)
    pad(f, "lip", t * (0.36 + 0.08 * m), 1.66 - arch * (0.13 + 0.36 * m), 1.72 + 0 * t, 0.02, 0.05)
    pad(f, "maw", t * (0.29 + 0.08 * m), 1.66 - arch * (0.05 + 0.33 * m), 1.72 + 0 * t, 0.075, 0.01)
    t = np.linspace(0, 1, 25)
    for s in (-1, 1):
        u = t if s > 0 else t[::-1]
        xs = np.sort(s * WIDE * u)
        mid = 1.95 - 0.27 * np.sin(np.pi * np.minimum(u * 0.86, 1)) ** 1.1 + (0.2 + 0.3 * p["curl"]) * u**3
        half = 0.045 + 0.245 * np.sin(np.pi * np.clip(0.16 + u * 0.84, 0, 1)) ** 0.8
        low = mid - half * 1.12 - 0.05 * np.abs(np.sin(u * 10.2 + 0.5)) * (1 - u) ** 0.5
        top = mid + half * 0.9 + 0.03 * np.abs(np.sin(u * 8 + 0.3))
        swing = p["puff"] * np.sin(np.pi * u * 0.7) * 0.1
        pad(f, "foam", xs, low + swing, top + swing * 0.6, 0.05, 0.24 + 0.1 * p["puff"], 9)
        # A few strokes along it, and bubbles on its lower edge
        for a, b, c in ((0.1, 0.62, 0.03), (0.22, 0.8, -0.07), (0.06, 0.4, -0.12)):
            q = [(s * WIDE * x, float(np.interp(x, t, (mid + swing) if s > 0 else (mid + swing)[::-1])) + c * (1 - x)) for x in np.linspace(a, b, 5)]
            stroke(f, q, 0.032, 0.292 + 0.07 * p["puff"])
        for x, r in ((0.2, 0.06), (0.42, 0.075), (0.62, 0.05)):
            y = float(np.interp(x, t, low if s > 0 else low[::-1]))
            f.ball("foam", (s * WIDE * x, y + 0.01, 0.12), r, 12)


NOSE = 2.24  # how high it is
TIP = (0.0, NOSE - 0.42, 0.62)  # where it drips, on the sheet


def nose(f, p):
    """The tap: a spigot, a red bulb, a spout that points down and a key to shut it with."""
    with f.frame(move(0, NOSE, 0)):
        f.lathe("brass", [(0.02, 0.0), (0.27, 0.0), (0.29, 0.05), (0.24, 0.1), (0.15, 0.13), (0.15, 0.3)], 26)
        f.ball("nose", (0, 0, 0.5), (0.25, 0.235, 0.27), 26)
        with f.frame(move(0, -0.12, 0.62), turn("x", 90)):
            f.lathe("brass", [(0.03, 0.0), (0.13, 0.0), (0.12, 0.14), (0.15, 0.2), (0.15, 0.27), (0.1, 0.27), (0.08, 0.2)], 20)
        with f.frame(move(0, 0.18, 0.44), turn("x", -90)):
            f.lathe("brass", [(0.03, -0.04), (0.13, -0.02), (0.12, 0.06), (0.065, 0.1), (0.055, 0.2)], 18)
            with f.frame(move(0, 0, 0.2), turn("z", 24 + p["tap"])):
                f.tube("brass", curve([(-0.24, 0, 0.0), (-0.12, 0, 0.04), (0, 0, 0.03), (0.12, 0, 0.04), (0.24, 0, 0.0)], 14),
                       [0.075, 0.045, 0.06, 0.045, 0.075], 12)


BUNG = (0.0, 0.98)


def belly(f, p):
    """The hole for the bung, and a ladder of brass bent into a watch chain, from a button to his left pocket."""
    with f.frame(move(*BUNG, 0), scale(1 if p["open"][1] < 0.3 else NONE)):
        f.lathe("hole", [(0.17, 0.012), (0.02, 0.012)], 22)
        f.lathe("hoop", [(0.17, 0.0), (0.24, 0.0), (0.24, 0.035), (0.17, 0.045)], 24)
    t = np.linspace(0, 1, 26)
    x = 0.64 + 0.98 * t
    y = 1.08 - 0.86 * (1 - (2 * t - 1) ** 2) * 0.62 - 0.12 * t
    d = np.gradient(np.stack([x, y], 1), axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    for o in (-0.085, 0.085):
        f.tube("gilt", np.column_stack([x + n[:, 0] * o, y + n[:, 1] * o, np.full(26, 0.07)]), 0.03, 8)
    for i in range(1, 25, 2):
        a, b = (np.array([x[i] + n[i, 0] * o, y[i] + n[i, 1] * o, 0.075]) for o in (-0.085, 0.085))
        f.rod("gilt", a, b, 0.026, segs=8)
    f.plate("hoop", [(1.4, 0.88), (1.82, 0.9), (1.82, 0.98), (1.4, 0.97)], 0.05, 0.03)


def cap(f, p):
    """The lid, in claret with gilt cord, and what he is on the band. Its frame is that of the top of the cask."""
    f.lathe("claret", [(1.27, -0.12), (1.3, -0.1), (1.3, 0.38), (1.31, 0.4)], 56)
    f.lathe("claret2", [(1.31, 0.4), (1.36, 0.5), (1.39, 0.62), (1.35, 0.71), (1.15, 0.77), (0.6, 0.82), (0.05, 0.83)], 56, crease=60)
    for z, r in ((-0.1, 1.3), (0.4, 1.315), (0.64, 1.39)):
        with f.frame(move(0, 0, z)):
            f.ring("gilt", r, 0.04, segs=56, thin=8)
    f.lathe("brass", [(0.05, 0.82), (0.2, 0.82), (0.2, 0.87), (0.1, 0.9), (0.1, 0.94), (0.16, 1.0), (0.1, 1.07), (0.02, 1.08)], 22)
    # Lettering, laid round the band
    glyphs = [STROKES.get(c) or LETTERS[c] for c in "PORTER"]
    high, gap = 0.29, 0.3
    x = -(sum(g[1] + gap for g in glyphs) - gap) * high / 2
    r = 1.305
    with f.shaped(lambda q: np.stack([(r + q[:, 2]) * np.cos(q[:, 0] / r), (r + q[:, 2]) * np.sin(q[:, 0] / r), q[:, 1]], 1)):
        for lines, wide in glyphs:
            for line in lines:
                for a, b in zip(line, line[1:]):
                    a, b = v(x + a[0] * high, a[1] * high), v(x + b[0] * high, b[1] * high)
                    d = unit(np.append(b - a, 0))[:2] * 0.2 * high / 2
                    s = v(-d[1], d[0])
                    f.plate("letter", [a - d - s, b + d - s, b + d + s, a - d + s], 0.03, 0.02)
            x += (wide + gap) * high
    # The peak
    n = 25
    a = np.linspace(-1, 1, n)
    out = 0.56 * np.maximum(1 - a * a, 0) ** 0.55
    rows = []
    for k, drop in ((0.0, 0.0), (0.5, 0.0), (1.0, 0.0), (1.0, -0.05), (0.5, -0.05), (0.0, -0.05)):
        q = 1.29 + out * k
        rows.append(np.stack([q * np.cos(a * 1.02), q * np.sin(a * 1.02), -0.12 - 0.2 * out * k ** 1.3 + drop], 1))
    grid(f, "peak", np.array(rows), np.arange(6)[:, None] * 0.2, a[None, :], 1.0, seam=False)
    f.tube("shine", rows[2][1:-1] + v(0, 0, -0.02), 0.03, 8)


# ---------------------------------------------------------------------------------------------------------------------
# Arms and legs
# ---------------------------------------------------------------------------------------------------------------------
BIG = 1.22  # his gloves


def hand(p, k):
    """The frame of a glove: the bar that it holds along y through the origin, the wrist on the side of x, its back up."""
    m = np.eye(4)
    x = unit(v(*p["wrists"][k]))
    z = v(0, -0.55, 0.8) if k == 0 else v(0, -0.7, 0.7)
    z = unit(z - x * x.dot(z))
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(z, x), z, p["right" if k == 0 else "left"]
    return m @ scale(BIG)


def arm(f, p, body, k):
    s = (-1, 1)[k]
    on = lambda q: apply_frame(body, flex(p)(np.array([q]))[0])
    a = math.radians(83 * s)
    r = float(radius(1.62))
    root = on((math.cos(a) * r, math.sin(a) * r, 1.62))
    out = unit(root - on((0, 0, 1.62)))
    loose = p["limp"]
    if loose:
        b = math.radians(50 * s)
        side = body @ slab(p)
        root = root * (1 - loose) + apply_frame(side, v(math.cos(b) * r, math.sin(b) * r, 1.75)) * loose
        out = unit(out * (1 - loose) + (side[:3, 1] * s) * loose)
    m = hand(p, k)
    wrist = at(m, 0.42, 0, 0.13)
    elbow, end = bent(root - out * 0.12, wrist, 0.84, 0.8, out * 0.9 - v(0, 0, 0.9))
    limb = sleeve([root - out * 0.12, root + (elbow - root) * 0.5 + out * 0.05, elbow, elbow + (end - elbow) * 0.55, end],
                  [0.36, 0.4, 0.34, 0.31, 0.27], np.cross(elbow - root, end - elbow) + 1e-6, 1.0, seed=3.0 + s)
    limb.draw(f, "claret", 37, 28)
    d = unit(end - elbow)
    with f.frame(aim(end - d * 0.18, d)):
        f.lathe("claret2", [(0.26, -0.16), (0.35, -0.14), (0.36, 0.06), (0.26, 0.1)], 24)
        for z in (-0.12, 0.03):
            with f.frame(move(0, 0, z)):
                f.ring("gilt", 0.36, 0.03, segs=24, thin=8)
        f.lathe("rubber", [(0.2, 0.06), (0.28, 0.08), (0.27, 0.2), (0.2, 0.24)], 22)
    glove(f, m, p["grip"][k], -s)
    # Epaulette
    with f.frame(aim(root + out * 0.1 + v(0, 0, 0.26), unit(out * 0.5 + v(0, 0, 0.9)), out)):
        f.lathe("gilt", [(0.3, -0.05), (0.35, 0.0), (0.33, 0.05), (0.18, 0.09), (0.02, 0.1)], 24, crease=70)
        for i in range(9):
            b = math.radians(-100 + 200 * i / 8)
            c, q = math.cos(b), math.sin(b)
            f.rod("gilt", (0.31 * c, 0.31 * q, 0.0), (0.4 * c, 0.4 * q, -0.24), 0.05, 0.045, 8)
    return m


def apply_frame(m, q):
    return m[:3, :3] @ np.asarray(q, float) + m[:3, 3]


def leg(f, p, body, k):
    s = (-1, 1)[k]
    x, y, z, to = p["feet"][k]
    boot = move(x, y, z) @ turn("z", 180 + to) @ move(-0.35, 0, 0.1) @ turn("y", -p["toes"][k]) @ move(0.35, 0, -0.1)
    ankle = at(boot, -0.05, 0, 0.62)
    hip = apply_frame(body, v(0.0, s * 0.62, 0.12))
    limb = sleeve([hip, (hip + ankle) / 2 + body[:3, 0] * 0.04, ankle, ankle - boot[:3, 2] * 0.1], [0.47, 0.46, 0.43, 0.42], body[:3, 1], 1.0,
                  seed=6.0 + s)
    limb.draw(f, "claret", 28, 28)
    with f.frame(boot):
        sole = [(-0.4, -0.2), (-0.32, -0.28), (0.2, -0.31), (0.6, -0.33), (0.78, -0.17), (0.78, 0.17), (0.6, 0.33), (0.2, 0.31), (-0.32, 0.28),
                (-0.4, 0.2)]
        f.plate("sole", sole, 0.11, 0.055)
        up = spline([(0.17, 0, 0.1, 0.56, 0.29), (0.17, 0, 0.2, 0.57, 0.31), (0.12, 0, 0.32, 0.46, 0.29), (0.0, 0, 0.42, 0.33, 0.28)], 5)
        a = np.linspace(0, TAU, 31)
        r = (np.abs(np.cos(a)) ** 2.4 + np.abs(np.sin(a)) ** 2.4) ** (-1 / 2.4)
        pts = np.stack([np.stack([q[0] + q[3] * r * np.cos(a), q[4] * r * np.sin(a), np.full(31, q[2])], 1) for q in up])
        grid(f, "boot", pts, np.arange(len(up))[:, None] * 0.03, a[None, :] * 0.4, 1.0)
        # Spats
        up = spline([(0.02, 0, 0.17, 0.48, 0.335), (0.0, 0, 0.3, 0.43, 0.335), (-0.04, 0, 0.46, 0.36, 0.33), (-0.05, 0, 0.62, 0.35, 0.34)], 5)
        pts = np.stack([np.stack([q[0] + q[3] * np.cos(a), q[4] * np.sin(a), np.full(31, q[2])], 1) for q in up])
        grid(f, "spat", pts, np.arange(len(up))[:, None] * 0.03, a[None, :] * 0.4, 1.0)
        for i in range(3):
            q = up[2 + i * 5]
            b = math.radians(52 * s)
            f.rivets("gilt", [(q[0] + q[3] * math.cos(b), q[4] * math.sin(b), q[2])], 0.045, (math.cos(b), math.sin(b), 0))


# ---------------------------------------------------------------------------------------------------------------------
# What he carries
# ---------------------------------------------------------------------------------------------------------------------
def lantern(f, p):
    """A watchman's lantern. It hangs from the origin; -z is down."""
    f.tube("black",
           curve([(-0.33, 0, -0.52), (-0.36, 0, -0.3), (-0.2, 0, -0.06), (0, 0, 0.0), (0.2, 0, -0.06), (0.36, 0, -0.3), (0.33, 0, -0.52)], 30), 0.035,
           8)
    f.lathe("brass",
            [(0.4, -0.62), (0.42, -0.56), (0.36, -0.5), (0.2, -0.36), (0.17, -0.34), (0.17, -0.26), (0.24, -0.24), (0.14, -0.16), (0.02, -0.14)], 28)
    on = p["lit"] > 0.5
    for mat, yes in (("lamp", on), ("dark", not on)):
        with f.frame(scale(1 if yes else NONE)):
            f.lathe(mat, [(0.3, -1.16), (0.33, -1.0), (0.33, -0.78), (0.3, -0.6)], 24)
    with f.frame(move(0, 0, -1.12), scale(1 if on else NONE)):
        f.lathe("flame", [(0.02, 0.0), (0.12, 0.1), (0.13, 0.2), (0.06, 0.36), (0.01, 0.46)], 14, crease=170)
    for i in range(6):
        a = (i + 0.5) / 6 * TAU
        c, s = math.cos(a), math.sin(a)
        f.rod("hoop", (0.36 * c, 0.36 * s, -1.2), (0.36 * c, 0.36 * s, -0.58), 0.028, segs=8)
    with f.frame(move(0, 0, -0.88)):
        f.ring("hoop", 0.36, 0.024, segs=28, thin=8)
    f.lathe("brass", [(0.05, -1.34), (0.4, -1.34), (0.44, -1.29), (0.42, -1.2), (0.32, -1.15), (0.05, -1.15)], 28)


def keys(f, p):
    """A ring of iron with the keys of the house."""
    with f.frame(move(0, 0, -0.3), UPRIGHT):
        f.ring("steel", 0.32, 0.036, segs=30, thin=8)
    for a, long, k in ((-34, 0.66, 0.9), (0, 0.78, 1.0), (31, 0.6, 0.85)):
        with f.frame(move(0, -0.03 * k, -0.3), turn("y", a + p["keys"] * 0.35 * k), move(0, 0, -0.32)):
            with f.frame(move(0, 0, -0.1), UPRIGHT):
                f.ring("key", 0.125, 0.045, segs=22, thin=8)
            f.rod("key", (0, 0, -0.2), (0, 0, -0.24 - long), 0.05, segs=10)
            f.lathe("key", [(0.05, -0.3), (0.085, -0.28), (0.085, -0.23), (0.05, -0.21)], 12)
            for z, w in ((0.06, 0.2), (0.2, 0.24)):
                f.block("key", (w, 0.07, 0.09), (0.04 + w / 2, 0, -0.24 - long + z), 0.012)


# ---------------------------------------------------------------------------------------------------------------------
# What runs out
# ---------------------------------------------------------------------------------------------------------------------
def drop(f, t, tip, floor):
    """A drop gathers at the nose, falls and is gone. `t` runs from 0 to 1."""
    gather, go = min(t / 0.6, 1.0), max((t - 0.6) / 0.24, 0.0)
    where = tip + v(0, 0, -0.06 - 0.06 * gather) if not go else v(tip[0], tip[1], tip[2] - 0.12 + (floor - tip[2] + 0.12) * min(go, 1.0) ** 2)
    seen = 0.06 < t < 0.84
    with f.frame(move(*where), scale((0.05 + 0.075 * gather) if seen else NONE)):
        f.lathe("ale", [(0.01, -1), (0.7, -0.7), (1, 0), (0.62, 0.8), (0.1, 1.9 if go else 1.5)], 14, crease=170)
    k = (t - 0.84) / 0.14
    for a in (0.3, 2.2, 3.4, 5.4):
        h = 0.3 * math.sin(math.pi * min(max(k, 0.0), 1.0))
        f.ball("ale", (tip[0] + math.cos(a) * (0.1 + 0.25 * k), tip[1] - 0.1, floor + 0.05 + h), 0.05 if 0 < k < 1 else NONE, 8)


def pour(f, p, start):
    """The jet out of the bung hole, thick and in lumps, and the foam where it lands."""
    a, b = p["jet"]
    on = b - a > 0.02
    end = v(-2.35, -0.55, 0.1)
    go = lambda t: start + (end - start) * v(t, t, t * t)
    ts = np.linspace(a, min(b, 1.0), 26) if on else np.linspace(0, 1, 26)
    r = [(0.1 + 0.07 * t) * (1 + 0.22 * math.sin(t * 25 - 9 * b)) * min(1.0, 0.4 + 5 * (t - a)) for t in ts]
    with f.named("ale"), f.frame(move(*start), scale(1 if on else NONE), move(*-start)):
        f.tube("ale", [go(t) for t in ts], r, 14)
        f.tube("shine2", [go(t) + v(0.0, -0.1, 0.075) for t in ts[2:-2]], [0.01, 0.035, 0.03, 0.035, 0.01], 8)
        for t, x, z, q in ((0.35, 0.1, 0.24, 0.05), (0.6, -0.1, 0.28, 0.07), (0.8, 0.14, 0.26, 0.05), (0.92, -0.24, 0.3, 0.06)):
            f.ball("ale", go(t) + v(x, 0, z), q if a < t < b - 0.05 else NONE, 10)


def puddle(f, k):
    """It spreads on the floor. Seen this flat it is a long dark tongue with an edge of foam."""
    a = np.linspace(0, TAU, 49)[:-1]
    edge = 1 + 0.07 * np.sin(3 * a + 1) + 0.05 * np.sin(5 * a + 2) + 0.03 * np.sin(9 * a)
    out = np.stack([np.cos(a) * edge, np.sin(a) * edge], 1)
    with f.frame(move(-0.1, 0.8, 0.0), scale(max(2.62 * k, NONE), max(1.55 * k, NONE), 1.0 if k > 0 else NONE)):
        f.plate("foam", out, 0.02, 0.012)
        f.plate("ale", out * 0.955, 0.02, 0.03)


# Heaps of foam: where, how far before him, how large; they come one after the other
FOAM = ((0.05, 0.2, 0.68, 0.82), (-0.95, 0.0, 0.58, 0.62), (0.95, -0.1, 0.6, 0.66), (0.1, -0.5, 0.74, 0.74), (-1.6, -0.2, 0.36, 0.42),
        (1.6, -0.3, 0.36, 0.46), (-0.62, -0.85, 0.57, 0.48), (0.75, -0.95, 0.6, 0.5))


def quilt(f, p):
    for n, (x, y, z, size) in enumerate(FOAM):
        k = min(max(p["foam"] * 1.6 - 0.6 * n / len(FOAM), 0.0), 1.0)
        wisp(f, SHEET, (x, y, z * (0.6 + 0.4 * k)), size * 1.35 * k, 0.36, seed=n + 3, lean=0.0)


def flash(f, at_, k):
    """Where the lantern lands: a star of light."""
    a = np.linspace(0, TAU, 21)[:-1]
    r = np.where(np.arange(20) % 2, 0.42, np.where(np.arange(20) % 4, 1.0, 0.72))
    star = np.stack([np.cos(a) * r, np.sin(a) * r], 1)
    with f.frame(move(*at_), SHEET, scale(max(k, NONE))), f.turning("z", 0):
        f.plate("lamp", star, 0.01, 0.0)
        f.plate("flame", star * 0.62, 0.01, 0.03)


def tun(**pose):
    p = {**REST, **pose}
    f = Wash()
    f.live = p["live"] > 0
    body = stand(p)
    shape = flex(p)
    puddle(f, p["pool"])
    with f.frame(body), f.shaped(shape):
        f.lathe("stain", [(1.12, 0.1), (0.02, 0.1)], 40)
        staves(f, p)
        hoops(f, p)
        with f.frame(slab(p)):
            with f.shaped(wrap):
                eyes(f, p)
                moustache(f, p)
                nose(f, p)
            hop, tip, slid = p["cap"]
            with f.frame(move(slid, 0, HIGH + 0.1 + hop), about((1.2, 0, 0), "y", tip)):
                cap(f, p)
        with f.frame(move(0.12 * p["open"][1], 0, -p["hoops"][2][1] * 0.3)), f.shaped(wrap):  # the chain goes down with the bilge hoop
            belly(f, p)
    place = lambda q, m=np.eye(4): apply_frame(body, shape(np.array([apply_frame(m, wrap(np.array([q], float))[0])]))[0])
    # The bung: a plug of pale wood
    w, *off, spun = p["bung_off"]
    m = body.copy()
    m[:3, 3] = place((*BUNG, 0.0)) * (1 - w) + v(*off) * w
    with f.frame(m, turn("y", spun), turn("y", 90)):
        f.lathe("cork", [(0.02, -0.14), (0.14, -0.14), (0.185, 0.12), (0.165, 0.19), (0.02, 0.2)], 20)
    m = arm(f, p, body, 0)
    near, ahead = p["lamp"][1], p["lamp"][0]
    held = lambda hand_, off: move(*(hand_[:3, 3] * (1 - off[0]) + v(*off[1:]) * off[0]))
    lamp = held(m, p["lamp_off"]) @ turn("x", near) @ turn("y", ahead)
    with f.frame(lamp):
        lantern(f, p)
    m = arm(f, p, body, 1)
    with f.frame(held(m, p["keys_off"]), turn("z", -12), turn("x", 62 * p["keys_off"][0]), turn("y", p["keys"])):
        keys(f, p)
    for k in (0, 1):
        leg(f, p, body, k)
    drop(f, p["drip"], place(TIP, slab(p)), 0.13)
    pour(f, p, place((*BUNG, 0.05)))
    quilt(f, p)
    flash(f, at(lamp, 0.0, 0.0, -0.85) + v(0, 0.7, 0), p["flash"])
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How he moves
# ---------------------------------------------------------------------------------------------------------------------
def idle(i):
    """He nods off, further and further, with a drop growing at the end of his nose. It falls, he starts up wide awake, and is tired again."""
    w = i / 24 * TAU
    z = through([(0, 0.0), (12, 0.92), (14.5, 1.0), (17.5, -0.45), (19.5, -0.4), (24, 0.0)], i)
    late = through([(0, 0.0), (2, -0.1), (13, 0.9), (15.5, 1.0), (18.5, -0.5), (20.5, -0.3), (24, 0.0)], i)
    snore = max(math.sin(w * 2 - 1.2), 0.0) * max(z, 0.0)
    x, y, h = REST["base"]
    (a, b, c), (d, e, g) = REST["right"], REST["left"]
    return dict(
        base=(x, y, h - 0.05 * z), lean=REST["lean"] + 1.1 * z, bend=REST["bend"] + 2.8 * z, swell=0.012 * math.sin(w * 2 - 1.2) * max(z, 0.0),
        lids=tuple(min(q + (0.55 if z > 0 else 0.62) * z, 0.97) for q in REST["lids"]), glance=(REST["glance"][0], REST["glance"][1] - 0.3 * z),
        brow=(REST["brow"][0] - 0.05 * z, REST["brow"][1] - 5 * z), puff=0.75 * snore, curl=-0.3 * late, mouth=0.25 * snore,
        cap=(0.12 * max(-late, 0.0), 1.5 * late, 0.0), right=(a, b, c - 0.1 * late), left=(d, e, g - 0.09 * late),
        lamp=(4.0 * math.sin(w - 0.6), 0.0), keys=5.0 * math.sin(w - 1.0),
        drip=through([(0, 0.0), (15, 0.6), (21, 1.0), (24, 1.0)], i),
    )


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    """Frame `i` on the way through `poses`, lit as he then stands."""
    return {**START, **play(i, START, poses, **fixed), "live": 1.0 if i else 0.0}


def off(name, *by):
    return tuple(a + b for a, b in zip(START[name], by))


def hit(i):
    """The staves ring, the cap jumps, and he looks down his nose to see what that was."""
    r, l = START["feet"]
    blow = dict(base=off("base", 0.26, 0.05, -0.05), lean=-7.0, bend=-5.0, gut=-0.24, swell=0.05, lids=(0.95, 0.9), brow=(-0.08, 16.0), mouth=0.75,
                puff=1.6, curl=0.9, cap=(0.3, -5.0, -0.05), right=(-2.3, 0.2, 2.85), left=(1.86, -1.0, 2.2), lamp=(-24.0, 0.0), keys=-16.0, tap=60.0,
                feet=((r[0], r[1], 0.12, r[3]), l), toes=(18.0, 0.0))
    ring = dict(base=off("base", 0.2, 0.05, -0.08), lean=-3.0, bend=1.0, gut=0.12, swell=-0.03, lids=(0.1, 0.08), glance=(-0.8, -0.35),
                brow=(0.07, -6.0), mouth=0.5, puff=0.6, curl=1.0, cap=(0.16, 6.0, 0.0), right=(-2.1, 0.3, 2.5), left=(2.05, -0.95, 1.9),
                lamp=(20.0, 0.0), keys=18.0, tap=-20.0)
    wobble = dict(base=off("base", 0.06, 0.0, -0.05), lean=6.0, bend=8.0, gut=-0.07, swell=0.02, lids=(0.22, 0.2), glance=(-0.8, -0.3),
                  brow=(0.0, 14.0), mouth=0.15, puff=0.2, curl=0.3, cap=(0.0, 3.0, 0.03), right=(-2.2, 0.3, 2.22), lamp=(-9.0, 0.0), keys=-9.0)
    return act(i, [(0, {}), (1, blow), (3, ring), (5, wobble), (7, {})])


def strike(i):
    """He winds himself up with the lantern behind his ear, then the belly comes, and round the outside of it the lantern."""
    r, l = START["feet"]
    wind = dict(base=off("base", 0.2, 0.0, -0.1), pan=78.0, lean=-2.0, bend=-3.0, gut=-0.1, lids=(0.14, 0.12), glance=(-0.9, 0.0), brow=(-0.03, 18.0),
                curl=0.6, right=(-2.3, 0.4, 3.2), lamp=(-20.0, 0.0), left=(2.1, -0.9, 1.95), keys=12.0)
    top = dict(base=off("base", 0.32, 0.05, -0.12), pan=84.0, lean=-7.0, bend=-8.0, gut=-0.16, swell=0.03, lids=(0.06, 0.04), glance=(-0.95, 0.0),
               brow=(-0.03, 22.0), mouth=0.3, curl=0.8, right=(-2.0, 0.35, 4.05), wrists=((0.25, 0.1, -0.9), START["wrists"][1]), lamp=(-26.0, 0.0),
               left=(2.1, -0.8, 2.15), keys=18.0, cap=(0.0, -3.0, -0.04), feet=((r[0] - 0.1, r[1], 0.16, r[3]), l), toes=(16.0, 0.0))
    bump = dict(base=off("base", -0.12, 0.0, -0.06), pan=54.0, lean=-6.0, bend=-3.0, gut=0.62, swell=0.03, lids=(0.0, 0.0), glance=(-0.7, 0.0),
                brow=(0.03, 24.0), mouth=1.0, puff=0.7, curl=1.0, right=(-1.62, -0.35, 3.0), wrists=((0.8, 0.5, 0.1), START["wrists"][1]),
                lamp=(84.0, 0.0), left=(1.86, -1.0, 2.4), keys=-15.0, cap=(0.16, -4.0, 0.0), feet=((r[0] - 0.42, r[1] - 0.1, 0.0, 58.0), l),
                toes=(0.0, 0.0))
    past = {**bump, "base": off("base", -0.16, 0.0, -0.12), "gut": 0.34, "lean": 0.0, "bend": 6.0, "lamp": (96.0, 0.0), "right": (-1.54, -0.4, 2.85),
            "keys": -12.0, "cap": (0.0, 4.0, 0.03), "mouth": 0.6, "lids": (0.12, 0.1), "swell": 0.0}
    back = dict(base=off("base", -0.1, 0.0, -0.06), pan=60.0, lean=5.0, bend=7.0, gut=-0.06, lids=(0.3, 0.3), glance=(-0.6, -0.1), brow=(0.0, 12.0),
                mouth=0.1, curl=0.3, right=(-2.0, 0.0, 2.45), lamp=(8.0, 0.0), keys=14.0, feet=((r[0] - 0.2, r[1], 0.12, 66.0), l), toes=(10.0, 0.0))
    return act(i, [(0, {}), (3, wind), (5, top), (7, bump), (9, past), (11, back), (13, {})], flash={7: 0.66, 8: 0.55, 9: 0.3}.get(i, 0.0))


def fall(i):
    """The bung goes and he runs empty. The hoops spring one after the other, the staves think about it, and then he opens like a flower. In the
    middle of it, under a quilt of his own foam, he is at last asleep."""
    r, l = START["feet"]
    jolt = dict(base=off("base", 0.08, 0.05, 0.02), lean=-4.0, bend=-2.0, gut=0.3, swell=0.07, lids=(0.0, 0.0), glance=(-0.3, -0.9),
                brow=(0.08, -14.0), mouth=0.6, curl=0.8, right=(-2.35, 0.2, 2.8), left=(2.0, -0.9, 2.3), lamp=(12.0, 0.0), keys=-10.0,
                cap=(0.1, 0.0, 0.0))
    spout = dict(base=off("base", 0.26, 0.15, -0.06), pan=70.0, lean=-8.0, bend=4.0, gut=0.05, swell=0.0, lids=(0.0, 0.0), glance=(-0.2, -1.0),
                 brow=(0.1, -18.0), mouth=1.0, curl=1.0, right=(-2.2, 0.1, 3.1), left=(2.05, -0.8, 2.7), lamp=(-14.0, 0.0), keys=16.0,
                 grip=(0.7, 0.8))
    empty = dict(base=off("base", 0.1, 0.35, -0.3), pan=74.0, lean=2.0, bend=5.0, gut=-0.1, swell=-0.11, lids=(0.45, 0.5), glance=(-0.1, -0.8),
                 brow=(0.0, -20.0), mouth=0.3, curl=-0.8, right=(-2.0, 0.3, 1.9), left=(2.0, -0.7, 1.4), lamp=(6.0, 0.0), keys=-6.0, grip=(0.3, 0.3))
    thump = dict(base=(0.0, 1.35, 0.06), pan=78.0, lean=0.0, bend=0.0, gut=0.0, swell=0.02, tall=0.97, lids=(0.35, 0.3), glance=(0.0, 0.1),
                 brow=(0.08, -10.0), mouth=0.4, curl=0.2, cap=(0.3, 0.0, 0.0), right=(-2.0, 0.3, 0.75), left=(2.05, 0.1, 0.72), grip=(0.0, 0.0),
                 feet=((-0.6, -0.75, 0.1, 88.0), (0.7, -0.8, 0.1, 80.0)), toes=(40.0, 46.0))
    stand_ = {**thump, "swell": 0.0, "tall": 1.0, "cap": (0.0, 0.0, 0.0), "lids": (0.6, 0.55), "mouth": 0.1,
              "feet": ((-0.62, -1.25, 0.34, 98.0), (0.66, -1.3, 0.34, 80.0)), "toes": (74.0, 80.0)}
    bed = {**stand_, "pan": 80.0, "panel": (-1.05, 0.98, 26.0), "limp": 1.0, "lids": (1.0, 1.0), "brow": (0.03, -8.0), "mouth": 0.0, "curl": 0.0,
           "cap": (0.0, 8.0, 0.08), "right": (-0.3, -0.95, 0.86), "left": (0.42, -1.0, 0.84), "wrists": ((-0.9, 0.2, 0.2), (0.9, 0.2, 0.2)),
           "grip": (0.25, 0.25)}
    sigh = {**bed, "puff": 0.9, "panel": (-1.05, 0.92, 24.0), "mouth": 0.2}
    p = act(i, [(0, {}), (1, jolt), (3, spout), (6, empty), (8, thump), (9, stand_), (12, bed), (13, sigh), (15, bed)])
    ease = lambda *q: through(list(q), i)
    p["open"] = (ease((8, 0.0), (11, 0.86), (12, 1.0), (13, 0.94), (14, 1.0)), ease((8, 0.0), (11, 1.0)))
    spring = lambda start, gap, down, tx, ty: (ease((start, 0.0), (start + 1, gap)), ease((start, 0.0), (start + 1, down * 0.3), (start + 3, down)),
                                               ease((start, 0.0), (start + 2, tx * 2.4), (start + 4, tx)),
                                               ease((start, 0.0), (start + 2, ty * 2.0), (start + 4, ty)))
    p["hoops"] = (spring(9, 6.0, 0.06, 0.0, 0.0), spring(8, 16.0, 0.42, 1.0, -2.0), spring(7, 32.0, 1.24, -3.0, 3.0),
                  spring(6, 88.0, 2.95, 5.0, -6.0))
    p["jet"] = {2: (0.0, 0.62), 3: (0.0, 1.0), 4: (0.0, 1.0), 5: (0.0, 1.0), 6: (0.08, 1.0), 7: (0.55, 1.0)}.get(i, (0.0, 0.0))
    p["pool"] = ease((3, 0.0), (6, 0.5), (12, 1.0))
    p["foam"] = ease((7, 0.0), (13, 1.0))
    p["lit"] = 1.0 if i < 12 else 0.0
    flown = through([(1, (-0.95, -1.4, 1.95, 60.0)), (2, (-2.0, -1.3, 2.2, 200.0)), (4, (-2.6, -0.6, 0.24, 520.0)), (5, (-2.45, -0.6, 0.55, 600.0)),
                     (7, (-2.2, -0.6, 0.24, 720.0)), (15, (-2.2, -0.6, 0.24, 720.0))], i)
    p["bung_off"] = (1.0, *flown) if i else START["bung_off"]
    p["lamp_off"] = (ease((6, 0.0), (8, 1.0)),
                     *through([(6, (-1.9, -0.2, 1.7)), (8, (-1.72, -0.5, 1.46)), (10, (-1.6, -0.6, 1.46)), (11, (-1.4, -0.6, 0.95)),
                                                         (12, (-1.3, -0.6, 0.54)), (15, (-1.3, -0.6, 0.54))], i))
    if i > 7:
        p["lamp"] = (through([(7, p["lamp"][0]), (8, -4.0), (9, 4.0), (10, 34.0), (11, 72.0), (12, 98.0), (13, 88.0), (14, 92.0), (15, 92.0)], i),
                     0.0)
    p["keys_off"] = (ease((5, 0.0), (7, 1.0)),
                     *through([(5, (1.95, -0.7, 1.7)), (6, (1.95, -0.7, 1.6)), (7, (1.95, -0.7, 0.95)), (8, (1.95, -0.6, 0.67)),
                               (15, (1.95, -0.6, 0.67))], i))
    return p


STUFFS = {
    "oak1": stuff((188, 122, 74), (62, 30, 16), 1.0, 0.5),
    "oak2": stuff((168, 104, 64), (58, 28, 16), 1.0, 0.52),
    "oak3": stuff((204, 138, 84), (66, 34, 18), 1.0, 0.48),
    "stain": stuff((178, 56, 58), (60, 12, 20), 1.0, 0.4),
    "hoop": stuff((146, 154, 184), (28, 28, 48), 1.0, 0.5),
    "claret": stuff((190, 40, 52), (66, 8, 18), 1.0, 0.42),
    "claret2": stuff((160, 30, 48), (58, 8, 18), 1.0, 0.45),
    "letter": stuff((255, 222, 120), (110, 62, 8), 1.0, 0.0, 0.7),
    "peak": stuff((66, 60, 84), (16, 13, 22), 1.0, 0.4),
    "shine": stuff((206, 210, 232), (40, 40, 60), 0.9, 0.1, 0.6),
    "white": stuff((255, 248, 224), (90, 60, 40), 0.7, 0.0, 0.8, True),
    "pupil": stuff((34, 22, 30), (16, 10, 16), 1.6, 0.0, 0.6),
    "lid": stuff((226, 130, 96), (90, 34, 24), 1.0, 0.25, 0.9),
    "lip": stuff((206, 96, 82), (84, 22, 22), 1.0, 0.2),
    "nose": stuff((232, 48, 44), (90, 8, 12), 1.0, 0.25),
    "foam": stuff((255, 242, 208), (104, 72, 44), 0.7, 0.16, 0.9),
    "pen": stuff((120, 84, 56), (84, 54, 34), 1.0, 0.0, 0.0),
    "rubber": stuff((252, 248, 238), (76, 70, 88), 0.6, 0.2, 0.9),
    "spat": stuff((248, 238, 214), (84, 68, 60), 0.7, 0.25, 0.9),
    "boot": stuff((92, 86, 116), (20, 16, 30), 1.0, 0.45),
    "sole": stuff((150, 104, 70), (50, 28, 18), 1.0, 0.3),
    "key": stuff((222, 228, 240), (44, 48, 70), 1.0, 0.25),
    "cork": stuff((236, 180, 112), (92, 54, 24), 1.0, 0.45),
    "ale": stuff((158, 74, 40), (60, 18, 10), 1.0, 0.15, 0.8),
    "shine2": stuff((255, 226, 170), (140, 90, 50), 0.9, 0.0, 0.3),
    "lamp": stuff((255, 232, 140), (150, 84, 8), 1.0, 0.0, 0.7, True),
    "flame": stuff((255, 250, 214), (190, 110, 20), 0.8, 0.0, 0.5, True),
    "dark": stuff((84, 82, 104), (22, 20, 34), 1.0, 0.4),
    "vapour": stuff((250, 226, 178), (90, 62, 44), 0.8, 0.0, 0.0),
    "vapour2": stuff((222, 184, 136), (90, 62, 44), 0.9, 0.0, 0.0),
    "stroke": stuff((92, 60, 42), (60, 36, 26), 1.0, 0.0, 0.0),
}

FOES = {"tun": dict(make=tun, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(44, 8, 8), stuffs=STUFFS, boss=True, hand=["--glow", 0],
                    **VIEW)}
