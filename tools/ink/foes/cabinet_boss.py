"""The Prime Minister: two cabinets back to back under one wig, with a face to each side, and they disagree. The door of No. 10 is between them, and
the weathercock on top points at whoever has the word.

Both halves are the Cabinet Minister of cabinet.py, the second one mirrored, with other drawers and so with another face. The nose is one long drawer
through both: when it comes out on one side it goes in on the other.
"""

from __future__ import annotations

import importlib.util
import math

import numpy as np

import cabinet
from bestiary import UPRIGHT
from cabinet import NECK, TOP, bump, curl, out, with_
from clock import disc
from hand import word
from kit import TAU, Foe, about, move, scale, stuff, turn, v
from still import play

VIEW = dict(yaw=14, raised=8)
NONE = 1e-4
APART = 0.9  # from the middle to the middle of each half

# The second face: a high round forehead, a snub nose, a long upper lip and hardly a chin. As in cabinet.ROWS, and as high, so that the drawers meet
OTHER = tuple((n, h, *new, half, wood, marks) for (n, h, _, _, _, half, wood, marks), new in zip(cabinet.ROWS, (
    (0.36, 0.44, 0.12), (0.50, 0.42, 0.06), (0.24, 0.22, 0.0), (0.26, 0.44, 0.0), (0.92, 0.66, 0.13), (0.34, 0.46, 0.0), (0.60, 0.70, 0.03),
    (0.62, 0.48, 0.05), (0.26, 0.24, 0.0), (0.44, 0.26, 0.12))))
SHUT = dict(a=cabinet.SHUT, b=tuple(-(r[2] + r[3]) / 2 for r in OTHER))
WEAR = {"satin": "satin2", "panel": "panel2", "rose": "rose2", "blue": "green", "walnut": "walnut2"}


class Halves(Foe):
    """A creature of which one half is the mirror image of the other: there triangles turn the other way round. And it may wear other stuffs."""
    wear: dict = {}

    def add(self, mat, pts, tris, *more, **named):
        hand = np.linalg.det(self.at[:3, :3]) * np.prod([np.linalg.det(m[:3, :3]) for _, m in self.shapes])
        if hand < 0:
            tris = np.array(tris, int)[:, ::-1]
        return super().add(self.wear.get(mat, mat), pts, tris, *more, **named)


def second_cabinet():
    """The module once more, with the drawers of the other face. Several figures are built at a time, so cabinet.ROWS itself has to stay as it is."""
    spec = importlib.util.spec_from_file_location("cabinet_b", cabinet.__file__)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.ROWS = OTHER
    return m


BUILT_BY = dict(a=cabinet, b=second_cabinet())


STANDS = dict(a=move(-APART, 0, 0), b=scale(-1, 1, 1) @ move(-APART, 0, 0))
HEADS = dict(
    a={**cabinet.REST, "crush": 0.0},
    b={**cabinet.REST, "crush": 0.0, "lid": 0.42, "frown": -17.0, "look": (0.12, 0.02)},
)
REST = dict(
    lean=0.0,  # degrees that all of it leans, toward the hero or back
    wig=(0.0, 0.0, 0.0),  # as in cabinet.py
    strewn=0.0,
    cock=(0.0, 0.0),  # where the weathercock points: 0 at the first face, 180 at the second; and how far it hangs its head
    pole=(0.0, 0.0, 5.72, 0.0),  # its foot, and how far it lies over
    door=0.0,  # degrees that it stands open
    post=(0.0, 0.0),  # the doorway: leaning over to the side, and back
    planks=0.0,  # 0..1: boards that burst out of the lower chest
    burst=(0.0, 0.0),
)


def leaning(deg):
    return about((-1.9 if deg > 0 else 1.9, 0, 0), "y", -deg)


def half(f, k, p, whole):
    m = STANDS[k]
    base = cabinet.rocked(p["pitch"], p["slide"], p["twist"])
    c = p["crush"]
    slid, tip = p["head"]
    on = base @ move(-slid, 0, -NECK * c) @ about((cabinet.FRONT if tip > 0 else cabinet.BACK, 0, NECK), "y", -tip)
    by = BUILT_BY[k]
    f.wear = WEAR if k == "b" else {}
    with f.frame(m):
        with f.frame(base, scale(1 + 0.05 * c, 1 + 0.05 * c, 1 - c)):  # its feet give way, and it is pressed flat
            by.lower_chest(f, p)
        with f.frame(on):
            by.upper_chest(f, p, whole @ m @ on, by.cards)
    f.wear = {}


# ---------------------------------------------------------------------------------------------------------------------
# What they share: the door, the wig, the weathercock
# ---------------------------------------------------------------------------------------------------------------------
def arch(w, low, high, n=16):
    """A doorway: straight up to `high`, and round above it."""
    a = np.linspace(0, math.pi, n)
    return [(-w, low), (w, low), *[(w * math.cos(q), high + w * math.sin(q)) for q in a]]


def number_ten(f, p):
    side, back = p["post"]
    with f.frame(move(0, -0.98, 0), turn("x", -back), turn("y", side)):
        f.block("stone", (1.36, 0.34, 0.2), (0, -0.12, 0.1), 0.02)
        f.block("stone", (1.2, 0.2, 0.18), (0, -0.05, 0.28), 0.02)
        with f.frame(UPRIGHT):
            f.plate("stone", arch(0.56, 0.36, 1.86), 0.14, 0.0)
            f.plate("void", arch(0.42, 0.36, 1.86), 0.02, 0.075)
            f.plate("glow", [(0.36 * x, 1.93 + 0.36 * y) for x, y in disc(1.0, 15, 0, 180)], 0.02, 0.09)
            for q in (0, 36, 72, 108, 144, 180):
                a = math.radians(q)
                f.rod("stone", (0, 1.92, 0.11), (0.39 * math.cos(a), 1.92 + 0.39 * math.sin(a), 0.11), 0.022, segs=8)
            f.block("stone", (0.94, 0.09, 0.1), (0, 1.86, 0.09), 0.01)
            for s in (-1, 1):
                f.block("stone", (0.14, 1.5, 0.12), (s * 0.5, 1.1, 0.1), 0.02)
            with f.frame(move(-0.42, 0, 0.1), turn("y", -p["door"])):  # hung on its left side
                f.plate("lacquer", [(0.0, 0.38), (0.84, 0.38), (0.84, 1.81), (0.0, 1.81)], 0.06)
                for x in (0.22, 0.62):
                    for y, h in ((0.61, 0.32), (1.0, 0.3), (1.6, 0.26)):
                        f.plate("lacquer2", [(x - 0.13, y - h / 2), (x + 0.13, y - h / 2), (x + 0.13, y + h / 2), (x - 0.13, y + h / 2)], 0.03, 0.035)
                with f.frame(move(0.42, 1.13, 0.055)):
                    word(f, "linen", "10", 0.25, 0.26)
                f.block("gilt", (0.3, 0.075, 0.04), (0.42, 0.81, 0.04), 0.01)
                f.ball("gilt", (0.42, 1.66, 0.05), (0.075, 0.09, 0.05), 14)
                with f.frame(move(0.42, 1.58, 0.07)):
                    f.ring("gilt", 0.075, 0.02, segs=20, thin=8)
                f.ball("gilt", (0.75, 1.02, 0.07), 0.045, 12)


# Rolls: where each lies on the head, how thick and how long, and where it ends: place and how far it is turned round
PILE = [*[((x, 0.0, 4.71), 0.275, 1.62) for x in (-1.65, -1.1, -0.55, 0.0, 0.55, 1.1, 1.65)],
        *[((x, 0.0, 5.16), 0.25, 1.5) for x in (-1.36, -0.82, -0.27, 0.27, 0.82, 1.36)], *[((x, 0.0, 5.57), 0.23, 1.4) for x in (-0.5, 0.0, 0.5)],
        *[((0.0, -0.9, z), r, 0.42) for z, r in ((4.04, 0.27), (3.5, 0.25), (3.0, 0.22))]]
ENDS = [((-2.75, -0.5, 0.275), 20), ((-1.75, -1.22, 0.275), 82), ((-1.1, -1.3, 0.8), 70), ((-0.35, -0.6, 2.35), 12), ((0.95, -1.28, 0.275), 100),
        ((1.75, -1.15, 0.8), 75),
        ((1.93, -1.25, 0.275), 52), ((-2.45, -0.95, 0.75), 55), ((-0.15, 0.1, 2.75), -10), ((0.32, -0.2, 2.35), -14), ((0.0, -0.5, 1.9), 20),
        ((0.55, 0.3, 2.7), 30),
        ((2.1, -0.75, 0.75), 25), ((-0.62, 0.2, 2.75), 5), ((-0.1, 0.0, 3.15), 8), ((0.35, 0.35, 3.1), -20),
        ((-1.3, -1.3, 1.32), 15), ((0.68, -1.3, 0.78), -25), ((1.62, -1.2, 1.29), 30)]


def wig(f, p, whole):
    hop, lag, spin = p["wig"]
    t = p["strewn"]
    for i, (((x, y, z), r, wide), (end, way)) in enumerate(zip(PILE, ENDS)):
        k = (1.0 + 0.35 * ((i * 5) % 3)) * (0.3 if i > 15 else 1.0) * (1.3 if i > 12 and i < 16 else 1.0)
        m = whole @ move(x + lag * k, y, z + hop * k)
        if t > 0:
            end = (end[0], end[1] + 0.12, end[2] + 0.02)
            q = min(max(t * 1.5 - 0.027 * ((i * 7) % 19), 0.0), 1.0)
            here = m[:3, 3] * (1 - q) + np.array(end) * q + v(0, -0.35 * math.sin(math.pi * q), 0.8 * math.sin(math.pi * q))
            m = move(*here) @ turn("z", way * q) @ turn("y", (240 if x > 0 else -240) * q)
        # Among the ruins the shade is asked for above them, for the two chests as they stood would throw theirs on every roll
        with f.passing(m, turn("y", spin * k), lit=move(0, 0, 5) @ m if t > 0 else None):
            curl(f, r, wide)


def weathercock(f, p, whole):
    x, y, z, over = p["pole"]
    way, hang = p["cock"]
    with f.frame(whole if p["strewn"] <= 0 else np.eye(4), move(x, y, z), turn("y", over)):
        f.rod("iron", (0, 0, -0.1), (0, 0, 0.92), 0.04, 0.03, segs=12)
        f.ball("gilt", (0, 0, 0.3), 0.12, 18)
        with f.passing(move(0, 0, 0.62), turn("z", way), turn("y", -hang)):
            f.rod("gilt", (-0.62, 0, 0), (0.62, 0, 0), 0.036, segs=10)
            with f.frame(UPRIGHT):
                f.plate("gilt", [(-0.98, 0.0), (-0.55, -0.2), (-0.62, 0.0), (-0.55, 0.2)], 0.06)
                f.plate("gilt", [(0.4, 0.0), (0.66, 0.2), (0.95, 0.2), (0.76, 0.0), (0.95, -0.2), (0.66, -0.2)], 0.06)
                # The cock, looking the same way
                f.plate("lake", [(-0.3, 0.42), (-0.2, 0.52), (-0.1, 0.36), (0.1, 0.3), (0.2, 0.52), (0.36, 0.56), (0.34, 0.26), (0.16, 0.08),
                                 (0.02, 0.02),
                                 (-0.14, 0.1), (-0.22, 0.28)], 0.06)
                f.plate("fire", [(-0.42, 0.4), (-0.27, 0.46), (-0.27, 0.36)], 0.05)


def boards(f, t):
    for i, (x, y, z, spin, long) in enumerate(((-2.7, -0.9, 1.6, 360, 0.7), (-1.5, -1.25, 2.2, -180, 0.55), (1.4, -1.25, 1.9, 360, 0.6),
                                               (2.4, -0.9, 1.5, -360, 0.7))):
        q = min(t * 1.8, 1.0)
        at = v(0.55 * x, -0.95, 0.7) * (1 - q) + v(x, y, 0.06) * q + v(0, 0, z * 4 * q * (1 - q) * 0.6)
        with f.passing(move(*at), turn("z", 35 * i - 40), turn("y", spin * q), scale(1.0 if t > 0 else NONE), lit=move(at[0], at[1] - 3, at[2])):
            f.block("suit2", (long, 0.16, 0.06), taper=(0.7, 0.8))


def leaves(f, p, whole):
    """What was filed: out of the nose in the strike, and out of both faces in the fall."""
    a, b = p["burst"]
    rng = np.random.default_rng(8)
    for i in range(26):
        u = rng.uniform(-1, 1, 6)
        if i < 10:
            t = max(a, 0.0)
            start, fly, g = v(-2.3 - 0.2 * i, 0.3 * u[0], 3.0), v(0.03 + 0.09 * u[1], -0.05 + 0.07 * u[2], 0.27 + 0.13 * u[3]), 0.062
            q = t / 7
            at = start + fly * t - v(0, 0, g * t * t / 2)
            size = 0.0 if t <= 0 else 1.0 if t < 5 else max(1 - (t - 5) / 2.0, 0.0)
        else:
            k, s = (i - 10) // 2, -1 if i % 2 else 1
            t = max(b - 0.25 * k, 0.0)
            start = v(s * (2.3 + 0.4 * abs(u[0])), -0.3 + 0.4 * u[1], 2.0 + 2.2 * abs(u[4]))
            end = v(s * (0.45 + 0.34 * k), -1.15 - 0.2 * abs(u[2]), 0.03 + 0.01 * k) if k < 6 else v(s * (1.5 + 0.4 * u[1]), 0.1 * u[2], 3.3)
            q = min(t / (8.5 + 1.5 * u[3]), 1.0)
            at = start + (end - start) * q + v(0, 0, 4 * (1.1 + 0.4 * u[5]) * q * (1 - q))
            size = 0.0 if t <= 0 or k >= 6 else 1.0
        free = 1 - min(q, 1.0) ** 5
        flutter = turn("x", 75 * math.sin(6 * q + 3 * u[1]) * free) @ turn("y", 80 * math.sin(5 * q + 2 * u[2]) * free)
        m = move(*at) @ turn("z", 90 * u[0] + 130 * q * u[5]) @ flutter
        if size <= 0.02:
            m, size = move(0, 0, 2), NONE
        with f.passing(m, scale(size)):
            f.block("leaf" if i % 3 else "leaf2", (0.5, 0.35, 0.02))
            f.block(("lake", "baize", "blue")[i % 3], (0.16, 0.1, 0.022), (0.1, 0.21, 0))


def minister(**change):
    p = {**REST, **change}
    f = Halves()
    whole = leaning(p["lean"])
    with f.frame(whole):
        for k in "ab":
            half(f, k, {**HEADS[k], **p.get(k, {})}, whole)
    with f.frame(whole if p["strewn"] <= 0 else np.eye(4)):
        number_ten(f, p)
    wig(f, p, whole)
    weathercock(f, p, whole)
    boards(f, p["planks"])
    leaves(f, p, whole)
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def soft(i, a, b):
    t = min(max((i - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def idle(i):
    """The first has the word, and the second rolls his eye. Then the weathercock turns, and it is the other way about."""
    w = i / 24 * TAU
    s, late = math.sin(w), math.sin(w - 0.9)
    turn_ = soft(i, 9.0, 12.0) - soft(i, 20.5, 23.5)  # 0: the first speaks, 1: the second
    first = bump(i, 0.5, 5.0) + 0.7 * bump(i, 4.5, 9.0)
    second = 0.8 * bump(i, 11.5, 15.0) + 0.6 * bump(i, 14.5, 17.5) + bump(i, 17.0, 21.0)
    says = lambda t, nose: out(lower=0.17 * t, upper=-0.08 * t, chin=0.11 * t, under=0.07 * t, nose=nose, brow=0.03 * late, forehead=0.012 * late)
    a, b = HEADS["a"], HEADS["b"]
    return dict(
        cock=(180.0 * turn_ + 5 * bump(i, 12.0, 15.0) - 5 * bump(i, 23.0, 24.0), 0.0),
        a=dict(drawers=says(first, 0.05 * s), lid=a["lid"] + 0.26 * turn_, look=(0.13 * turn_, 0.03 * turn_), frown=8.0 * turn_, ear=2.5 * late),
        b=dict(drawers=says(second, -0.05 * s), lid=0.56 - 0.26 * turn_, look=(0.13 * (1 - turn_), 0.03 * (1 - turn_)),
               frown=-17.0 + 5.0 * (1 - turn_), ear=2.5 * late),
    )


START = {**REST, **idle(0)}
HEAD = {k: {**HEADS[k], **START[k]} for k in "ab"}


def act(i, shared, a, b, **fixed):
    """The pose from three tracks: what both share, and each face for itself."""
    return {**START, **play(i, START, shared, **fixed), "a": {**HEAD["a"], **play(i, HEAD["a"], a)}, "b": {**HEAD["b"], **play(i, HEAD["b"], b)}}


def hit(i):
    """All drawers slam shut on both sides, the weathercock spins, and for once they look the same. Then each puts on his own face again."""
    def one(k, late):
        shut = dict(head=(-0.04, -1.2), drawers=SHUT[k], lid=0.0, look=(0.08, 0.0), frown=-13.0, ear=46.0)
        blank = dict(head=(0.0, 0.0), drawers=SHUT[k], lid=0.0, look=(0.08, 0.0), frown=-13.0, ear=-8.0)
        jaw = dict(drawers=with_(SHUT[k], chin=0.05, under=0.0, lower=0.05, upper=-0.3), lid=0.1, look=(0.06, 0.0), frown=-10.0, ear=18.0)
        nose = dict(drawers=out(nose=0.12, bridge=0.05, brow=-0.3, forehead=-0.12, eye=-0.2), lid=0.5, ear=-6.0)
        return [(0, {}), (1, shut), (2.6 + late, blank), (3.8 + late, jaw), (5.6 + late, nose), (7, {})]

    shared = [(0, {}), (1, dict(lean=-4.5, wig=(0.12, 0.09, 0.0), door=26.0, cock=(150.0, 0.0))),
              (3, dict(lean=1.6, wig=(0.0, 0.03, 0.0), door=-0.0, cock=(420.0, 0.0))),
              (5, dict(wig=(0.02, -0.02, 0.0), door=8.0, cock=(385.0, 0.0))), (6, dict(cock=(352.0, 0.0))), (7, dict(cock=(360.0, 0.0)))]
    p = act(i, shared, one("a", 0.0), one("b", 0.35))
    return {**p, "cock": START["cock"]} if i == 7 else p


def strike(i):
    """The first draws in his nose, and it grows on the other; then it shoots out at the hero through both of them, and the second is left without."""
    a = [(0, {}), (2, dict(head=(-0.03, -1.0), drawers=out(nose=-0.7, bridge=-0.3, brow=0.06, upper=-0.2, lower=-0.18, chin=-0.16, under=-0.1),
                           lid=0.5, look=(0.0, 0.0), frown=6.0, ear=-10.0)),
         (5, dict(head=(-0.05, -1.5), drawers=out(nose=-1.0, bridge=-0.42, brow=0.12, upper=-0.3, lower=-0.28, chin=-0.26, under=-0.15,
                                                  forehead=0.08), lid=0.62, look=(0.0, 0.0), frown=10.0, ear=-16.0)),
         (7, dict(head=(0.08, 1.2), drawers=out(nose=1.16, bridge=0.52, brow=0.12, upper=0.02, lower=0.2, chin=0.16, under=0.05), lid=0.08,
                  look=(-0.03, 0.0), frown=16.0, ear=52.0)),
         (8, dict(head=(0.05, 1.0), drawers=out(nose=1.06, bridge=0.5, brow=0.05, lower=0.12, chin=0.1, under=0.03), lid=0.14, look=(-0.03, 0.0),
                  frown=13.0, ear=10.0)),
         (9, dict(head=(0.05, 1.0), drawers=out(nose=1.13, bridge=0.52, brow=0.08, lower=0.05, chin=0.05), lid=0.14, look=(-0.03, 0.0), frown=13.0,
                  ear=20.0)),
         (12, dict(drawers=out(nose=0.15, bridge=0.05, chin=-0.03), lid=0.6, frown=3.0, ear=-8.0)), (13, {})]
    gone = SHUT["b"][4] + 0.02
    b = [(0, {}), (2, dict(drawers=out(nose=0.16, bridge=0.05), lid=0.3, look=(0.0, -0.03), frown=-17.0)),
         (5, dict(drawers=out(nose=0.17, bridge=0.1, brow=0.08), lid=0.0, look=(-0.1, -0.06), frown=-24.0, ear=-12.0)),
         (7, dict(head=(-0.03, -1.0), drawers=out(nose=gone, bridge=-0.3, lower=0.3, upper=-0.1, chin=0.3, under=0.16, forehead=0.1), lid=0.0,
                  look=(-0.06, -0.08), frown=-26.0, ear=46.0)),
         (9, dict(drawers=out(nose=gone, bridge=-0.3, lower=0.34, upper=-0.1, chin=0.34, under=0.18, forehead=0.08), lid=0.0, look=(0.12, -0.02),
                  frown=-26.0, ear=-10.0)),
         (11, dict(drawers=out(nose=-0.4, bridge=-0.1, lower=0.1, chin=0.1), lid=0.7, frown=-14.0, ear=8.0)), (13, {})]
    shared = [(0, {}), (2, dict(lean=-2.0, wig=(0.0, -0.05, 0.0))), (5, dict(lean=-4.5, wig=(0.0, 0.06, 0.0), cock=(-14.0, 0.0))),
              (7, dict(lean=2.6, wig=(0.06, 0.12, 0.0), door=30.0, cock=(16.0, 0.0))),
              (8, dict(lean=1.2, wig=(0.0, -0.06, 0.0), door=12.0, cock=(-10.0, 0.0))), (9, dict(lean=1.8, door=4.0, cock=(5.0, 0.0))),
              (12, dict(lean=-1.0)), (13, {})]
    return act(i, shared, a, b, burst=(max(i - 6.0, 0.0) if i < 13 else 0.0, 0.0))


def fall(i):
    """The government falls. Everything runs out on both sides; they cannot agree on which face to fall, first this way, then that way; and so it
    breaks down the middle. The rolls come down over the ruins, and at the end both shut their eyes at the same time."""
    def one(k, far, nose):
        s = 1 if k == "a" else -1  # who is on the side it leans to
        spill = out(all=far, nose=nose, bridge=far * 0.9, forehead=far + 0.1)
        flat = out(all=-0.12, forehead=0.12, brow=-0.05, nose=-0.55, bridge=-0.2, upper=-0.2, lower=0.12, chin=0.1)
        low = out(all=-0.16, forehead=0.16, brow=0.0, nose=-0.42, bridge=-0.2, upper=-0.2, lower=0.2, under=0.1, chin=0.26)
        down = dict(crush=0.6, pitch=9.0, slide=(-0.12 if k == "a" else 0.28, 0.0, 0.0), twist=3.0 * s, drawers=flat, lid=0.0, look=(0.0, -0.05),
                    frown=-20.0, ear=60.0, head=(0.05, 3.0), sash=-30.0)
        end = {**down, "crush": 0.62, "pitch": 10.0, "drawers": low, "head": (0.07, 4.5)}
        return [(0, {}), (1, dict(head=(-0.04, -1.0), drawers=out(all=-0.15, nose=-0.5, bridge=-0.2), lid=0.0, look=(0.06, 0.0), frown=-10.0,
                                  ear=30.0)),
                (3, dict(drawers=spill, lid=0.0, look=(-0.03, -0.05), frown=-18.0, ear=-10.0)),
                (4.6, dict(drawers=spill, lid=0.0, look=(-0.06 * s, -0.08), frown=-20.0, ear=12.0 * s)),
                (6.4, dict(drawers=spill, lid=0.0, look=(0.08 * s, -0.08), frown=-20.0, ear=-12.0 * s)),
                (7.8, dict(drawers=spill, crush=0.0, pitch=2.0, lid=0.0, look=(0.0, 0.08), frown=-24.0, ear=0.0)),
                (9, down), (10, {**down, "crush": 0.55, "pitch": 7.5, "drawers": low, "ear": -10.0, "sash": 20.0}),
                (11, {**end, "lid": 0.2, "ear": 25.0, "sash": -10.0}),
                (13, {**end, "lid": 0.55, "frown": -6.0, "ear": 0.0, "sash": 0.0}), (14, {**end, "lid": 1.0, "frown": 4.0, "ear": 0.0, "sash": 0.0}),
                (15, {**end, "lid": 1.0, "frown": 4.0, "ear": 0.0, "sash": 0.0})]

    shared = [(0, {}), (1, dict(lean=-3.0, wig=(0.12, 0.08, 0.0), cock=(80.0, 0.0), door=20.0)),
              (3, dict(lean=1.0, wig=(0.05, -0.05, 0.0), cock=(400.0, 0.0), door=5.0)),
              (4.6, dict(lean=8.0, wig=(0.0, -0.14, 0.0), cock=(720.0, 0.0), door=0.0)),
              (6.4, dict(lean=-6.5, wig=(0.0, 0.14, 0.0), cock=(1260.0, 0.0), door=50.0)),
              (7.8, dict(lean=0.0, wig=(0.0, 0.0, 0.0), cock=(1500.0, 0.0), pole=REST["pole"], door=20.0)),
              (9, dict(cock=(1600.0, 10.0), pole=(0.05, 0.0, 4.9, 6.0), post=(3.0, 0.0), door=60.0)),
              (11, dict(cock=(1700.0, 40.0), pole=(0.12, -0.1, 3.1, 20.0), post=(-5.0, 4.0), door=30.0)),
              (12, dict(cock=(1712.0, 64.0), pole=(0.12, -0.1, 3.2, 14.0), post=(-4.0, 3.0), door=70.0)),
              (13, dict(cock=(1705.0, 50.0), pole=(0.12, -0.1, 3.1, 18.0), post=(-5.0, 4.0), door=84.0)),
              (15, dict(cock=(1708.0, 58.0), pole=(0.12, -0.1, 3.1, 17.0), post=(-5.0, 4.0), door=80.0))]
    return act(i, shared, one("a", 0.55, 0.8), one("b", 0.32, 0.06), strewn=min(max((i - 7.8) / 6.0, 0.0), 1.0),
               planks=min(max((i - 7.8) / 5.0, 0.0), 1.0), burst=(0.0, max(i - 2.0, 0.0)))


STUFFS = {
    **cabinet.STUFFS,
    "satin2": stuff((222, 132, 92), (84, 34, 18), 1.0, 0.4),
    "panel2": stuff((244, 168, 122), (92, 40, 24), 1.0, 0.35),
    "rose2": stuff((236, 104, 96), (90, 20, 22), 1.0, 0.35),
    "walnut2": stuff((132, 66, 62), (44, 16, 18), 1.0, 0.5),
    "green": stuff((92, 170, 108), (16, 56, 34), 1.0, 0.35),
    "stone": stuff((255, 246, 226), (84, 66, 62), 0.6, 0.25),
    "lacquer": stuff((66, 66, 88), (14, 12, 22), 1.0, 0.35),
    "lacquer2": stuff((98, 100, 128), (18, 16, 30), 1.0, 0.3),
    "linen": stuff((255, 252, 240), (250, 246, 236), 0.6, 0.0, 0.3, True),
}

FOES = {"cabinet_boss": dict(make=minister, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), **VIEW, room=(104, 10, 30), stuffs=STUFFS,
                             boss=True)}
