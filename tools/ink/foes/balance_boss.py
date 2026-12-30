"""The Last Assay: the Assayer grown up. He has stepped out onto the drawers of his own glass case, and its two doors stand open behind him like wings.
Three weights in one another are his tiara, his robe is that of a judge, and his pans are large enough to stand in. A cushion lies ready in the
front one; in the other is a feather, and nothing else has ever been in it.

He throws his crown into the feather's pan to see what the hero weighs. In the end it is his own head that lies on the cushion.

Robe, face, beam and pans are those of balance.py, larger, and so are the pendulums. New are the case, its doors and the panes in them, each of which
falls for itself: `case`, `door` and `rig`, which says where everything is.
"""

from __future__ import annotations

import functools
import math

import numpy as np

import balance as small
from balance import EYES, bowl, coat, cord, ease, eyeglass, face, flown, mix, shoulders, slack, spine, stirrup, swing, weight
from clock import FACE, at
from kit import TAU, Foe, about, aim, curve, move, scale, stuff, turn, unit, v
from steam import facing, wisp
from still import play

VIEW = dict(yaw=20, raised=9)
FACING = facing(**VIEW)
NONE = 1e-4

TOP = 0.86  # of the drawers he stands on
BIG = 1.2  # his head against that of an Assayer
ARM = 2.2  # from the knife edge to the hook of a pan
SPAN = ARM / small.ARM
HANG, GATHER = 1.86, small.GATHER * SPAN  # from the hook down to the rim of the pan, and to where the three chains part
PAN = 1.3  # the pans against those of an Assayer
BOWL = small.BOWL * PAN
HEAD = 1.4  # from the knife edge up to the middle of the face
CROWN = ((0.44, 0.34, 0.17), (0.33, 0.29, 0.0), (0.215, 0.23, 0.0))  # the three weights of the tiara: radius, height, brim

HALF = 1.6  # half the width of the case, which is the width of a door
EAVES, PEAK = 3.5, 5.05  # how high the case is at the sides and in the middle, above the drawers
FRONT, DEEP = 1.15, 0.95  # where the front of the case is behind him, and how deep it is
CASE = move(0.42, FRONT, TOP)

REST = dict(
    box=(0.0, 0.0, 0.0),  # how far it all has slid, is lifted, and degrees that it tips toward the hero
    drawers=(0.0, 0.0),
    spine=(14.0, -9.0, -15.0, 11.0),  # of the pillar from the foot to the neck: degrees toward the hero
    beam=4.0,  # degrees that the front end is up
    beam_at=None,  # a frame, when it has come off its edge
    front=(0.0, 0.0),  # pans: degrees outward to the hero, and toward the viewer
    rear=(0.0, 0.0),
    pans=(None, None),  # frames, when they have come off their hooks
    hooks=(None, None),
    pointer=4.0,
    look=34.0,
    nod=-6.0,
    tilt=2.0,
    head=(0.0, 0.0),
    lids=0.42,
    brow=(-13.0, 0.08),
    glass=(0.0, 0.0, 0.0),  # the eyeglass, off the eye
    hop=(0.0, 0.0, 0.0),  # how high each weight of the tiara is off its place
    slip=0.0,
    hats=(None, None, None),  # frames, when they are not on his head
    doors=(20.0, 20.0),  # degrees that the wings are swept back
    leaves=(None, None),  # frames of the doors, when they are off their hinges
    panes=None,  # frames of the twelve panes, when they are out of the doors
    fold=0.0,  # 0..1: how far the posts of the case have given
    roof=(0.0, 0.0),  # how far the roof has slid and tipped by itself
    plume=None,
    cushion=None,
    dust=0.0,
)


# ---------------------------------------------------------------------------------------------------------------------
# Where everything is
# ---------------------------------------------------------------------------------------------------------------------
def hinged(here, s, back):
    """The frame of a door on the side `s`, whose sheet runs outward from the hinge and up."""
    a = math.radians(back)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2] = (s * math.cos(a), math.sin(a), 0), (0, 0, 1), (math.sin(a), -s * math.cos(a), 0)
    return here @ move(s * (HALF + 0.02), -0.06, 0.02) @ m


def rig(p):
    """The frames of all that moves, in the room."""
    x, z, tip = p["box"]
    box = move(x, 0, z) @ about((-1.7 if tip > 0 else 1.7, 0, 0), "y", -tip)
    bend, top = spine(p)
    neck = box @ move(0, 0, TOP) @ top
    beam = p["beam_at"] if p["beam_at"] is not None else move(*neck[:3, 3]) @ turn("y", p["beam"])
    hooks, pans = [], []
    for s, name, k in ((-1, "front", 0), (1, "rear", 1)):
        h = move(*at(beam, s * ARM, 0, -0.02)) if p["hooks"][k] is None else p["hooks"][k]
        a, b = p[name]
        hang = h @ turn("x", -b) @ turn("y", a)
        hooks.append(hang if p["hooks"][k] is None else h)
        pans.append(hang @ move(0, 0, -HANG) if p["pans"][k] is None else p["pans"][k])
    hx, hz = p["head"]
    head = neck @ move(hx, 0, HEAD + hz) @ about((0, 0, -0.7), "y", -p["nod"]) @ turn("z", p["look"]) @ about((0, 0, -0.7), "x", -p["tilt"])
    hats, z = [], 0.96
    for k, (r, h, _) in enumerate(CROWN):
        # What is farther up slips farther
        hats.append(
            head @ about((-0.1, 0, 0.95), "y", -p["slip"] * (1 + 0.5 * k)) @ move(0.24, 0, z + p["hop"][k]) if p["hats"][k] is None else p["hats"][k]
        )
        z += h
    here = box @ CASE
    leaves = [hinged(here, s, p["doors"][k]) if p["leaves"][k] is None else p["leaves"][k] for k, s in enumerate((-1, 1))]
    return dict(box=box, bend=bend, neck=neck, beam=beam, hooks=hooks, pans=pans, head=head, hats=hats, case=here, leaves=leaves)


# ---------------------------------------------------------------------------------------------------------------------
# The case
# ---------------------------------------------------------------------------------------------------------------------
def drawers(f, p):
    """What he stands on: the drawers of the case, one over the other, on levelling screws."""
    for x in (-1.5, 1.5):
        for y in (-0.62, 1.85):
            with f.frame(move(x, y, 0)):
                f.lathe("gilt", [(0.03, 0), (0.19, 0), (0.21, 0.05), (0.17, 0.09), (0.08, 0.1), (0.08, 0.2), (0.03, 0.2)], 18)
    deep, mid = 2.95, 0.62
    f.block("mahogany", (3.6, deep, 0.12), (0, mid, 0.2), 0.035)
    f.block("mahogany", (3.36, deep - 0.2, 0.5), (0, mid, 0.46), 0.02)
    f.block("gilt", (3.42, deep - 0.14, 0.04), (0, mid, 0.28), 0.0)
    f.block("mahogany", (3.56, deep, 0.12), (0, mid, TOP - 0.1), 0.04)
    f.block("mahogany", (1.7, 1.3, 0.07), (0, 0, TOP - 0.03), 0.03)
    for k, x in enumerate((-0.82, 0.82)):
        out = 0.42 * p["drawers"][k]
        with f.frame(move(x, mid - deep / 2 + 0.09 - out, 0.47)):
            f.block("oak", (1.44, 0.08, 0.3), (0, 0, 0), 0.015)
            f.block("hole", (1.26, 0.5, 0.22), (0, 0.29, -0.01))
            for q in (-0.5, 0.5):
                f.ball("gilt", (q, -0.09, 0), 0.065, 14)
            f.block("ivory", (0.4, 0.03, 0.18), (0, -0.045, 0), 0.01)
            for z in (0.035, -0.03):
                f.block("hole", (0.27, 0.02, 0.02), (0, -0.06, z))


def case(f, p):
    """Four posts, a back of green baize and a roof like that of a little temple. The posts give at the knee when all is over."""
    a = math.radians(86 * p["fold"])
    h = EAVES / 2
    knee, high = h * math.sin(a), h * math.cos(a)
    x0 = HALF - 0.08
    for y, r in ((0.0, 0.085), (DEEP, 0.07)):
        for x in (-x0, x0):
            f.tube("mahogany", [(x, y, 0.0), (x + knee, y, high)], [r, r], 12)
            f.tube("mahogany", [(x + knee, y, high), (x, y, 2 * high)], [r, r], 12)
            f.ball("gilt", (x + knee, y, high), r * 1.5, 14)
            with f.frame(move(x, y, 0)):
                f.lathe("gilt", [(0.03, 0), (0.15, 0), (0.15, 0.05), (0.11, 0.09), (0.11, 0.14), (0.03, 0.14)], 16)
    # The back, in two halves that fold with the posts
    y = DEEP - 0.03
    for low, top, i, j in ((0.02, high, 0.0, knee), (high, 2 * high, knee, 0.0)):
        pts = [(-x0 + i, y, low), (x0 + i, y, low), (x0 + j, y, top), (-x0 + j, y, top)]
        f.add("baize", pts + [(q[0], y + 0.05, q[2]) for q in pts], [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6)])
    slid, tipped = p["roof"]
    with f.frame(move(slid, 0, 2 * high), turn("y", tipped)):
        rise = PEAK - EAVES
        with f.frame(np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)):
            f.plate("baize", [(-x0, 0), (x0, 0), (0, rise)], 0.05, -y)
        mid = DEEP / 2
        for s in (-1, 1):
            way = unit(v(-s * (HALF + 0.24), 0, rise + 0.22))
            eave = v(s * (HALF + 0.24), mid, -0.14)
            f.beam("mahogany", eave, v(-s * 0.02, mid, rise + 0.12), DEEP + 0.4, 0.13, up=np.cross(way, (0, s, 0)) * -1, bevel=0.03)
            for off, y1 in ((0.0, -0.25), (0.0, DEEP + 0.23)):
                f.tube("gilt", [eave * v(1, 0, 1) + v(0, y1, off), v(0, y1, rise + 0.12 + off)], [0.085, 0.085], 10)
            f.ball("gilt", (s * (HALF + 0.26), -0.25, -0.1), 0.13, 16)
        # On top an urn, for the ashes of whatever was too light
        with f.frame(move(0, 0.1, rise + 0.17)):
            f.block("mahogany", (0.42, 0.42, 0.14), (0, 0, 0.0), 0.03)
            f.lathe(
                "gilt",
                [
                    (0.03, 0.06),
                    (0.15, 0.07),
                    (0.07, 0.14),
                    (0.07, 0.2),
                    (0.2, 0.32),
                    (0.23, 0.44),
                    (0.17, 0.52),
                    (0.2, 0.56),
                    (0.1, 0.64),
                    (0.04, 0.74),
                    (0.015, 0.8),
                ],
                22,
                crease=50,
            )


ROOT = v(0.02, 1.15)  # where the glazing bars of a door meet, as the bones of a wing do
WIDE = HALF - 0.04
RIM = np.array(
    [
        (0, 0),
        (WIDE * 0.55, 0.42),
        (WIDE, 0.95),
        (WIDE + 0.04, 2.0),
        (WIDE + 0.09, 3.2),
        (WIDE + 0.16, PEAK + 0.12),
        (WIDE * 0.45, EAVES + 0.45 * (PEAK - EAVES) - 0.05),
        (0, EAVES - 0.06),
    ],
    float,
)
PANES = [(0, 1), (1, 2, 3), (3, 4), (4, 5), (5, 6), (6, 7)]
MIDDLES = [np.vstack([ROOT[None], RIM[list(q)]]).mean(0) for q in PANES]


def door(f, p, k, leaf):
    """A door of the case, a wing: its glazing bars spread from the hinge like the bones of one. `k` says which."""
    s = (-1, 1)[k]
    with f.frame(leaf):
        ring = np.column_stack([RIM, np.zeros(len(RIM))])
        for i in range(len(RIM)):
            j = (i + 1) % len(RIM)
            f.beam("mahogany", ring[i], ring[j], 0.13, 0.1, up=(0, 0, 1), bevel=0.02)
        for i in (0, 2, 5, 7):
            f.ball("gilt", ring[i], 0.1 if i != 5 else 0.15, 14)
        for i in (1, 3, 4, 5, 6):
            f.tube("gilt", [v(*ROOT, 0), ring[i]], [0.06, 0.035], 8)
        with f.frame(move(*ROOT, 0)):
            f.lathe("gilt", [(0.03, -0.1), (0.15, -0.1), (0.17, -0.05), (0.17, 0.05), (0.15, 0.1), (0.03, 0.1)], 18)
        for z in (0.35, EAVES - 0.45):
            f.rod("gilt", (-0.05, z - 0.14, 0), (-0.05, z + 0.14, 0), 0.055, segs=10)
        # The lock is on the edge that is outside now
        f.block("gilt", (0.1, 0.36, 0.16), (WIDE + 0.04, 2.0, 0), 0.02)
    for n, q in enumerate(PANES):
        c = MIDDLES[n]
        here = leaf @ move(*c, 0) if p["panes"] is None else p["panes"][k * len(PANES) + n]
        out = np.vstack([ROOT[None], RIM[list(q)]]) - c
        # Nothing takes the light from the glass, wherever it is
        with f.passing(here, lit=move(0, 0, 60) @ here):
            f.plate("glass" if n % 2 else "glass2", out, 0.03)
            # Light lies across it in two strips
            far = out[1:].mean(0)
            side = v(-far[1], far[0]) / np.linalg.norm(far)
            for w, off, a, b in ((0.05, 0.05, -0.1, 0.42), (0.025, -0.05, 0.0, 0.36)):
                i, j = far * a + side * off, far * b + side * off
                f.plate("glint", [i - side * w / 2, j - side * w / 2, j + side * w / 2, i + side * w / 2], 0.012, s * 0.024)


# ---------------------------------------------------------------------------------------------------------------------
# Pans, and what lies in them
# ---------------------------------------------------------------------------------------------------------------------
LINKS = 13
CHAIN = math.hypot(HANG - GATHER - 0.08, BOWL - 0.02)


def chain(f, a, b):
    way = curve(slack(a, b, CHAIN), 2 * LINKS + 1)
    for i in range(LINKS):
        p, q = way[2 * i], way[2 * i + 2]
        m = aim((p + q) / 2, q - p, up=(0, 1, 0)) @ turn("z", 90 * (i % 2) + 20)
        w, h = 0.062, np.linalg.norm(q - p) / 2 + 0.016
        ring = [(w * math.cos(t), 0, h * math.copysign(abs(math.sin(t)) ** 0.75, math.sin(t))) for t in np.linspace(0, TAU, 13)]
        with f.frame(m):
            f.tube("chain", ring, 0.034, 6, caps=False)


SEAT = move(0.0, 0.0, 0.0)  # of the cushion in its pan
UPRIGHT = move(0.12, 0.05, -0.46) @ turn("z", 12) @ turn("y", 14) @ scale(1.32)  # of the feather in its


def cushion(f, m):
    """A velvet cushion with four tassels. Please take a seat."""
    n = 44
    a = np.arange(n) / n * TAU
    c, s = np.cos(a), np.sin(a)
    square = np.stack([np.sign(c) * np.abs(c) ** 0.55, np.sign(s) * np.abs(s) ** 0.55], 1)
    pull = 1 + 0.12 * np.abs(np.sin(2 * a)) ** 3
    with f.frame(m, turn("z", 24)):
        rows = [(0.1, -0.17), (0.34, -0.15), (0.5, -0.08), (0.56, 0.0), (0.5, 0.08), (0.34, 0.15), (0.18, 0.15), (0.05, 0.12)]
        for mat, some in (("velvet", rows),):
            pts = np.vstack([np.column_stack([square * (r * (1 + (pull - 1)[:, None] * (r > 0.4))), np.full(n, z)]) for r, z in some])
            tri = [
                t
                for i in range(len(some) - 1)
                for j in range(n)
                for q, w in ((i * n + j, i * n + (j + 1) % n),)
                for t in ((q, w, q + n), (w, w + n, q + n))
            ]
            tri += [((len(some) - 1) * n, (len(some) - 1) * n + j, (len(some) - 1) * n + j + 1) for j in range(1, n - 1)]
            f.add(mat, pts, tri, True)
        f.tube("gilt", np.vstack([np.column_stack([square * 0.57 * pull[:, None], np.zeros(n)])] * 2)[: n + 1], 0.03, 8, caps=False)
        for x in (-1, 1):
            for y in (-1, 1):
                q = v(x, y, 0) * 0.62
                f.ball("gilt", q, 0.075, 12)
                f.tube("gilt", [q, q + v(x * 0.1, y * 0.1, -0.08), q + v(x * 0.15, y * 0.15, -0.2)], [0.03, 0.06, 0.085], 10)


def crown(f, k):
    """One of the three weights that are his tiara, the lowest with a brim."""
    r, h, brim = CROWN[k]
    weight(f, r, h, "brass", brim)
    f.lathe("cobalt", [(r - 0.04, 0.1), (r + 0.017, 0.1), (r + 0.012, 0.19), (r - 0.04, 0.19)], 30)
    for i in range(5):
        a = math.radians(180 + 72 * i + 36)
        f.ball("ruby" if k else "gilt", ((r + 0.01) * math.cos(a), (r + 0.01) * math.sin(a), 0.145), 0.045, 10)


def last(**pose):
    p = {**REST, **pose}
    f = Foe()
    b = rig(p)
    with f.frame(b["box"]):
        drawers(f, p)
        with f.frame(CASE):
            case(f, p)
        with f.frame(move(0, 0, TOP)), f.shaped(b["bend"]):
            coat(f)
    for k in range(2):
        door(f, p, k, b["leaves"][k])
    with f.frame(b["beam"], scale(SPAN)):
        shoulders(f)
    with f.frame(b["neck"], scale(BIG)):
        f.rod("steel", (0, 0, -0.32), (0, 0, 0.56), 0.13, segs=16)
        with f.frame(turn("z", p["look"] * 0.5)):
            f.lathe("ivory", [(0.18, 0.3), (0.3, 0.38), (0.46, 0.56)], 22, arc=(-140, 140))
            f.lathe("gilt", [(0.1, 0.32), (0.26, 0.34), (0.26, 0.39), (0.1, 0.41)], 22)
    large = b["head"] @ scale(BIG)
    with f.frame(large), f.turning("z", 0), f.frame(FACE):  # throws no shade on the chest
        face(f, p)
    with f.frame(large):
        f.rod("gilt", (0.2, 0, 0.8), (0.2, 0, 1.0), 0.07, segs=12)
    lens = eyeglass(f, p, large)
    cord(f, lens, at(b["neck"], 0.14, -0.44, -0.55), 1.9)
    for k in range(2):
        with f.frame(b["hooks"][k], scale(SPAN)):
            stirrup(f)
        with f.frame(b["pans"][k], scale(PAN)):
            bowl(f, p)
        for a in EYES:
            chain(
                f,
                at(b["hooks"][k], 0.09 * math.cos(a), 0.09 * math.sin(a), -GATHER),
                at(b["pans"][k], (BOWL + 0.04) * math.cos(a), (BOWL + 0.04) * math.sin(a), 0.12),
            )
    cushion(f, b["pans"][0] @ SEAT if p["cushion"] is None else p["cushion"])
    small.plume(f, {"plume": b["pans"][1] @ UPRIGHT if p["plume"] is None else p["plume"]}, None)
    for k in range(3):
        with f.frame(b["hats"][k]):
            crown(f, k)
    for i, (x, y, z, right, up, size) in enumerate(
        ((-1.6, -0.9, 0.3, -0.7, 0.35, 0.5), (1.9, -0.9, 0.35, 0.6, 0.4, 0.52), (0.5, 0.2, 1.5, 0.1, 0.9, 0.5), (-0.6, 0.4, 1.3, -0.5, 0.8, 0.42))
    ):
        t = p["dust"] * 1.15 - 0.05 * i
        t = t if 0 < t < 1 else 0.0
        wisp(
            f,
            FACING,
            v(x, y, z) + FACING[:3, 0] * right * t + FACING[:3, 1] * up * t,
            size if t > 0 else 0.0,
            0.1 + 0.9 * t,
            seed=i + 3,
            lean=160.0 if right < 0 else 18.0,
        )
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How he moves
# ---------------------------------------------------------------------------------------------------------------------
def hung(poses, **more):
    """Lets both pans of a clip hang as they must, where the pose does not say how."""
    made = [rig({**REST, **p}) for p in poses]
    for k, name in enumerate(("front", "rear")):
        deg = swing([m["hooks"][k][[0, 2], 3] for m in made], **more)
        for p, a in zip(poses, deg):
            p.setdefault(name, (float(a), 0.0))
    return poses


@functools.cache
def idles():
    """A breath that opens the wings a little, and the beam sways once and comes to rest."""
    out = []
    for i in range(24):
        w = i / 24 * TAU
        s, late = math.sin(w), math.sin(w - 0.9)
        sway = 7.0 * math.sin(TAU * i / 12) * math.exp(-i / 11) * ease(i / 2) * (1 - ease((i - 18) / 6))
        a, b, c, d = REST["spine"]
        wing = 8.0 * (late - math.sin(-0.9))
        out.append(
            dict(
                beam=REST["beam"] + sway,
                pointer=REST["pointer"] + 2.6 * sway,
                spine=(a + 1.4 * s, b + 1.4 * s, c + 0.6 * s, d - 2.4 * s),
                nod=REST["nod"] + 1.4 * (late - math.sin(-0.9)),
                lids={15: 0.72, 16: 0.98, 17: 0.72}.get(i, REST["lids"]),
                doors=(REST["doors"][0] - wing, REST["doors"][1] - wing),
            )
        )
    hung(out, beat=14.0, damp=0.12, loops=6, heed=2.2)
    for name in ("front", "rear"):  # all clips begin with pans that hang straight down
        first = out[0][name][0]
        for p in out:
            p[name] = (p[name][0] - first, 0.0)
    return out


def idle(i):
    return dict(idles()[i])


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    """Frame `i` on the way through `poses`, each a frame number and what differs then from the start."""
    return {**START, **play(i, START, poses, **fixed)}


def clip(n, make):
    """All frames of a clip, with both pans left for `hung` to say."""
    poses = [make(i) for i in range(n)]
    for p in poses:
        del p["front"], p["rear"]
    return poses


@functools.cache
def hits():
    """The blow goes into the glass: one wing claps back, the other follows, and the three weights leave his head one after the other."""
    back = dict(
        box=(0.06, 0.0, -3.0),
        spine=(9.0, -16.0, -25.0, -15.0),
        beam=-12.0,
        nod=-14.0,
        tilt=9.0,
        look=24.0,
        lids=0.02,
        brow=(14.0, 0.12),
        glass=(0.1, 0.1, 0.42),
        hop=(0.16, 0.42, 0.78),
        slip=-8.0,
        drawers=(0.7, 0.2),
        doors=(62.0, -14.0),
    )
    over = dict(
        box=(0.06, 0.0, -1.2),
        spine=(13.0, -11.0, -18.0, 8.0),
        beam=14.0,
        nod=2.0,
        tilt=-6.0,
        look=40.0,
        lids=0.05,
        brow=(10.0, 0.12),
        glass=(0.16, -0.62, 0.26),
        hop=(0.0, 0.18, 0.62),
        slip=5.0,
        drawers=(1.0, 0.8),
        doors=(-12.0, 48.0),
    )
    fore = dict(
        box=(0.02, 0.0, 1.2),
        spine=(16.0, -4.0, -8.0, 15.0),
        beam=0.0,
        nod=5.0,
        tilt=4.0,
        lids=0.6,
        brow=(-16.0, 0.02),
        glass=(0.06, -0.3, 0.12),
        hop=(0.0, 0.0, 0.1),
        slip=4.0,
        drawers=(0.3, 0.4),
        doors=(34.0, 8.0),
    )
    needle = (4, 31, -31, 27, -20, 15, 0, 4)
    out = clip(8, lambda i: act(i, [(0, {}), (1, back), (3, over), (5, fore), (7, {})], pointer=needle[i]))
    hung(out, beat=8.0, damp=0.12, home=3, heed=0.45)
    for i, b in enumerate((0, 6, 13, 12, 6, 0, -2, 0)):
        for name, s in (("front", 1), ("rear", -1)):
            out[i][name] = (out[i][name][0] * (1.0 if s > 0 else 0.4), float(b if s > 0 else -b * 0.4))
    return out


def hit(i):
    return dict(hits()[i])


FLOOR = 0.62 * PAN  # height of the rim of a pan that stands


@functools.cache
def strikes():
    """He folds his wings and throws the three weights into the feather's pan, one, two, three. It goes down to the floor, the wings fly open, and the
    front pan comes up under whoever stands there. Then it all swings back and he catches his crown."""
    bow = dict(
        box=(0.04, 0.0, 0.0), spine=(14.0, 4.0, 12.0, 24.0), beam=1.0, nod=18.0, look=30.0, lids=0.7, brow=(-8.0, 0.04), slip=6.0, doors=(2.0, 2.0)
    )
    toss = dict(
        box=(0.04, 0.0, -2.5), spine=(9.0, -14.0, -26.0, -16.0), beam=-8.0, nod=-22.0, look=30.0, lids=0.3, brow=(-10.0, 0.12), doors=(-22.0, -22.0)
    )
    wait = dict(
        box=(0.04, 0.0, -2.5), spine=(9.0, -13.0, -22.0, -4.0), beam=-13.0, nod=-12.0, look=32.0, lids=0.35, brow=(-16.0, 0.12), doors=(-30.0, -30.0)
    )
    turnover = dict(
        box=(0.0, 0.14, 2.0), spine=(8.0, -4.0, -4.0, 6.0), beam=4.0, nod=-2.0, look=32.0, lids=0.35, brow=(-20.0, 0.06), doors=(6.0, 0.0)
    )
    blow = dict(box=(-0.1, 0.04, 4.0), spine=(13.0, 4.0, 4.0, 9.0), beam=33.0, nod=-3.0, look=34.0, lids=0.36, brow=(-22.0, 0.08), doors=(38.0, 34.0))
    past = dict(box=(-0.12, 0.0, 3.0), spine=(13.0, 5.0, 5.0, 10.0), beam=38.0, nod=-2.0, look=34.0, lids=0.4, brow=(-20.0, 0.1), doors=(46.0, 42.0))
    stay = dict(box=(-0.1, 0.0, 2.5), spine=(13.0, 4.0, 2.0, 9.0), beam=35.0, nod=-4.0, look=34.0, lids=0.42, brow=(-16.0, 0.12), doors=(40.0, 38.0))
    fling = dict(
        box=(-0.08, 0.0, 0.0), spine=(12.0, -4.0, -8.0, 8.0), beam=9.0, nod=-12.0, look=32.0, lids=0.35, brow=(-8.0, 0.1), doors=(24.0, 24.0)
    )
    ready = dict(
        box=(0.04, 0.03, -2.0), spine=(12.0, -13.0, -22.0, 2.0), beam=-8.0, nod=-14.0, look=33.0, lids=0.3, brow=(-6.0, 0.12), doors=(12.0, 14.0)
    )
    catch = dict(
        box=(0.0, 0.0, 0.8),
        spine=(16.0, -4.0, -8.0, 15.0),
        beam=8.0,
        nod=4.0,
        lids=0.75,
        brow=(-12.0, 0.05),
        slip=4.0,
        hop=(0.0, 0.06, 0.2),
        doors=(16.0, 17.0),
    )
    needle = (4, 0, -8, -20, -30, -31, -8, 28, 31, 30, 6, -16, 12, 4)
    out = clip(
        14,
        lambda i: act(
            i,
            [
                (0, {}),
                (2, bow),
                (3, toss),
                (5, wait),
                (6, turnover),
                (7, blow),
                (8, past),
                (9, stay),
                (10, fling),
                (11, ready),
                (12, catch),
                (13, {}),
            ],
            pointer=needle[i],
        ),
    )
    # The front pan is drawn back past his robe and let go; behind, only the pull of the hook moves the pan
    arm = ((0, 0), (-3, 0), (-8, 3), (-17, 10), (-24, 18), (-28, 22), (2, 16), (48, 4), (54, 0), (44, 0), (12, 0), (-18, 6), (-6, 2), (0, 0))
    for p, a in zip(out, arm):
        p["front"] = tuple(map(float, a))
    hung(out, beat=9.0, damp=0.14, home=3, heed=0.35)
    # A pan that would go through the floor stands on it, and its chains are slack
    for p in out:
        m = rig(p)["pans"][1].copy()
        if m[2, 3] < FLOOR:
            m[:3, :3] = np.eye(3)
            m[:3, 3] = max(rig(p)["hooks"][1][0, 3], 2.7), -0.1, FLOOR
            p["pans"] = (None, m)
    made = [rig(p) for p in out]
    # The crown goes up in three parts, over the beam and into the pan, where each finds its place; and back again
    lying = [(-0.42, -0.3, -0.42, 0), (0.42, -0.36, -0.4, 0), (0.05, -0.62, -0.36, 0)]
    for i in range(4, 13):
        hats = []
        for k in range(3):
            leave, land = 3.0 + 0.25 * k, 5.6 + 0.35 * k
            up, home = 9.4 + 0.2 * (2 - k), 11.6 + 0.4 * k
            x, y, z, deg = lying[k]
            if i <= leave or i >= home:
                hats.append(None)
            elif i < land:
                t = (i - leave) / (land - leave)
                hats.append(flown(made[3]["hats"][k], made[6]["pans"][1] @ move(x, y, z), t, 1.15 + 0.35 * k, 360 if k else 330))
            elif i <= up:
                bounce = {8: 0.22, 9: 0.05}.get(i, 0.0) * (1 + 0.4 * k)
                hats.append(made[i]["pans"][1] @ move(x, y, z + bounce) @ turn("y", (8 - 6 * k) * (i - 8)))
            else:
                t = (i - up) / (home - up)
                hats.append(flown(made[9]["pans"][1] @ move(x, y, z), made[12]["hats"][k], t, 1.7 + 0.4 * k, -360))
        out[i]["hats"] = tuple(hats)
    # The feather is blown up by it and takes its time to come down
    there = [m["pans"][1] @ UPRIGHT for m in made]
    for i, t, x, z, deg in (
        (6, 0.0, 0.05, 0.2, 10),
        (7, 0.0, 0.2, 1.3, 30),
        (8, 0.1, 0.35, 1.9, 48),
        (9, 0.3, 0.1, 1.9, 10),
        (10, 0.55, 0.2, 1.25, -24),
        (11, 0.8, 0.08, 0.6, 14),
        (12, 0.95, 0.0, 0.12, -5),
    ):
        out[i]["plume"] = move(x, 0, z) @ mix(there[6], there[13], t) @ turn("y", deg)
    # The cushion stays a moment behind when the pan stops
    for i, up in ((8, 0.3), (9, 0.24), (10, 0.02)):
        out[i]["cushion"] = made[i]["pans"][0] @ move(0, 0, up) @ SEAT @ turn("y", 12 * up / 0.3)
    return out


def strike(i):
    return dict(strikes()[i])


def drop(a, b, t, hop=0.0):
    """Falling from the frame `a` to where it lies in `b`, faster and faster."""
    m = mix(a, b, t)
    m[2, 3] = a[2, 3] + (b[2, 3] - a[2, 3]) * t * t + hop * 4 * t * (1 - t)
    return m


def seen(right, away, up=0.0):
    """A place as the viewer sees it."""
    return turn("z", -VIEW["yaw"]) @ move(right, away, up)


# Where the panes come to lie, the six of the front wing and then those of the other: right, away, and how they are turned
SHARDS = [
    (-1.3, -1.35, 20),
    (-2.6, -0.75, 80),
    (-2.3, -1.3, 150),
    (-3.5, 1.3, 40),
    (-2.7, 1.9, 100),
    (-0.6, -1.5, 60),
    (0.9, -1.45, 10),
    (2.0, -0.95, 70),
    (1.5, -1.35, 140),
    (1.9, 1.5, 30),
    (1.5, 2.0, 110),
    (0.2, -1.4, 50),
]


@functools.cache
def falls():
    """The beam slips off its edge and the pans come down where they hung. The panes fall out of the wings, the wings off the case, and the roof comes
    down on what is left. He looks on; then he bows, lower and lower, until his head lies on the cushion and is weighed. It is the feather that is
    still up."""
    jolt = dict(
        box=(0.1, 0.0, -3.0),
        spine=(9.0, -14.0, -22.0, -4.0),
        beam=13.0,
        nod=-12.0,
        lids=0.03,
        brow=(12.0, 0.1),
        hop=(0.08, 0.24, 0.46),
        slip=-6.0,
        drawers=(0.3, 0.3),
        glass=(0.05, 0.05, 0.2),
        doors=(48.0, 44.0),
    )
    slip = dict(
        box=(0.1, 0.0, -1.5),
        spine=(8.0, -8.0, -12.0, 10.0),
        nod=6.0,
        look=30.0,
        tilt=8.0,
        lids=0.03,
        brow=(14.0, 0.1),
        slip=6.0,
        drawers=(0.6, 0.7),
        glass=(0.14, -0.7, 0.2),
        doors=(-6.0, 4.0),
    )
    light = dict(
        box=(0.08, 0.0, 0.6),
        spine=(11.0, -14.0, -20.0, 0.0),
        nod=8.0,
        look=26.0,
        tilt=-4.0,
        lids=0.03,
        brow=(16.0, 0.1),
        slip=2.0,
        drawers=(0.6, 1.0),
        glass=(0.12, -0.62, 0.05),
        doors=(26.0, 30.0),
    )
    watch = {
        **light,
        "box": (0.08, 0.0, 0.0),
        "spine": (12.0, -10.0, -10.0, 16.0),
        "nod": 16.0,
        "look": 44.0,
        "lids": 0.15,
        "glass": (0.12, -0.64, 0.05),
    }
    follow = {**watch, "spine": (13.0, 4.0, 16.0, 40.0), "look": 34.0, "nod": 6.0, "lids": 0.35, "brow": (8.0, 0.06), "slip": 10.0}
    deep = {
        **follow,
        "spine": (15.0, 34.0, 66.0, 92.0),
        "look": 42.0,
        "nod": -14.0,
        "lids": 0.5,
        "brow": (6.0, 0.0),
        "glass": (0.12, -0.5, 0.3),
        "head": (0.0, -0.1),
    }
    laid = {**deep, "spine": (15.0, 44.0, 90.0, 124.0), "look": 46.0, "nod": -40.0, "lids": 0.7, "head": (0.0, -0.22)}
    up = {**laid, "spine": (15.0, 42.0, 86.0, 118.0), "nod": -34.0, "lids": 0.8}
    end = {**laid, "lids": 0.98, "nod": -42.0, "brow": (2.0, 0.0)}
    needle = (4, 31, -31, 28, -24, 18, -10, 4, 0, 0, 8, 16, -12, 6, -2, 0)
    out = clip(
        16,
        lambda i: act(
            i,
            [(0, {}), (1, jolt), (3, slip), (5, light), (7, watch), (9, follow), (11, deep), (12, laid), (13, up), (14, end), (15, end)],
            pointer=needle[i],
        ),
    )
    hung(out, beat=9.0, damp=0.14, heed=0.45)
    made = [rig(p) for p in out]
    # The beam comes down in front of the drawers and leans against them
    n = made[3]["neck"][:3, 3]
    beams = {
        3: (n[0] - 0.25, -0.1, n[2] + 0.02, -14, 0),
        4: (-0.3, -0.6, 2.9, -26, 6),
        5: (-0.3, -1.05, 1.8, -24, 12),
        6: (-0.15, -1.25, 0.95, -12, 18),
        7: (0.0, -1.28, 0.42, 2, 24),
        8: (0.0, -1.28, 0.52, -3, 24),
    }
    for i in range(3, 16):
        x, y, z, a, lean = beams.get(i, (0.0, -1.28, 0.42, 1, 24))
        out[i]["beam_at"] = move(x, y, z) @ turn("x", -lean) @ turn("y", a)
    fronts = {
        4: (-2.5, 0.0, 1.35, 12),
        5: (-2.7, 0.0, FLOOR - 0.02, -13),
        6: (-2.78, 0.05, FLOOR + 0.1, 7),
        7: (-2.8, 0.05, FLOOR - 0.03, -2),
        12: (-2.86, 0.05, FLOOR - 0.03, 7),
        13: (-2.84, 0.05, FLOOR - 0.03, -3),
    }
    rears = {4: (2.55, 0.0, 1.5, -10), 5: (2.62, 0.0, FLOOR + 0.12, 14), 6: (2.66, 0.0, FLOOR + 0.12, -9), 7: (2.66, 0.0, FLOOR - 0.02, 4)}
    for i in range(4, 16):
        x, y, z, a = fronts.get(i, (-2.84, 0.05, FLOOR, 0))
        front = move(x, y, z) @ turn("y", a)
        x, y, z, a = rears.get(i, (2.66, 0.0, FLOOR, 0))
        rear = move(x, y, z) @ turn("y", a)
        out[i]["pans"] = (front, rear)
        t = ease((i - 3) / 4)
        hooks = []
        for s, to in ((-1, v(-1.75, -1.5, 0.24)), (1, v(1.9, -1.5, 0.24))):
            start = at(out[3]["beam_at"], s * ARM, 0, -0.02)
            hooks.append(move(*(start * (1 - t) + to * t)) @ turn("x", 80 * t))
        out[i]["hooks"] = tuple(hooks)
    # The wings: first they lose their glass, then they fall on their backs
    for i in range(3, 16):
        leaves, panes = [], []
        for k, s in enumerate((-1, 1)):
            here = rig(out[i])["leaves"][k]
            t = min(max((i - 5.6 - 0.8 * k) / 3.0, 0.0), 1.0)
            if t > 0:
                bump = {9: 3.0, 10: -1.0}.get(i, 0.0) if t >= 1 else 0.0
                stand = seen(s * 1.3 - 0.15, 1.9, max(0.88 * (1 - t * 2.2), 0.1)) @ turn("x", -(86 - bump) * t * t)
                m = np.eye(4)
                m[:3, 0], m[:3, 1], m[:3, 2] = (s, 0, 0), (0, 0, 1), (0, -s, 0)
                here = mix(rig(out[5])["leaves"][k], stand @ m, min(t * 3, 1.0)) if t < 0.34 else stand @ m
            leaves.append(here)
            for n_, c in enumerate(MIDDLES):
                late = 3.0 + 0.75 * k + (0.9, 0.2, 1.5, 0.6, 1.9, 1.2)[n_]
                u = min(max((i - late) / (2.2 + 0.25 * c[1]), 0.0), 1.0)
                x, y, deg = SHARDS[k * len(PANES) + n_]
                flat = seen(x, y, 0.06 + 0.012 * n_) @ turn("z", deg)
                begin = here if u == 0 else rig(out[min(int(math.ceil(late)), 5)])["leaves"][k]
                panes.append(drop(begin @ move(*c, 0), flat, u, 0.35 if n_ != 3 else 0.6) if u > 0 else here @ move(*c, 0))
        out[i]["leaves"], out[i]["panes"] = tuple(leaves), tuple(panes)
    for i in range(16):
        keyed = lambda *row: float(np.interp(i, *zip(*row)))
        out[i]["fold"] = keyed((6, 0), (7, 0.1), (8, 0.34), (9, 0.72), (10, 0.98), (11, 0.93), (12, 0.97), (15, 0.97))
        out[i]["roof"] = (keyed((6, 0), (10, 0.35), (15, 0.38)), keyed((6, 0), (7, -3), (8, 4), (9, 10), (10, 7), (11, 9), (12, 8), (15, 8)))
        out[i]["dust"] = keyed((8, 0), (9, 0.15), (15, 0.95))
    # The tiara goes the way of all weights, each its own
    made = [rig(p) for p in out]
    spots = [(-1.25, -1.62, 0.62, 90, 200), (-0.35, -1.85, 0.34, 90, 330), (0.55, -2.0, 0.215, 90, 20)]
    for i in range(8, 16):
        hats = []
        for k, (x, y, r, down, yaw) in enumerate(spots):
            leave = 10.4 - 0.9 * k
            t = min(max((i - leave) / 3.2, 0.0), 1.0)
            on = made[min(int(leave), 15)]["hats"][k]
            hats.append(None if t <= 0 else drop(on, move(x, y, r + 0.01) @ turn("z", yaw) @ turn("y", down), t, 0.5))
        out[i]["hats"] = tuple(hats)

    # The feather, from side to side as feathers fall, back into its pan
    def wafted(x, y, z, deg):
        return move(x, y, z) @ turn("z", 12) @ turn("y", deg) @ scale(1.32) @ move(0, 0, -0.7)

    drift = {
        4: (2.2, 3.1, 40),
        5: (2.4, 4.1, 14),
        6: (2.2, 4.9, -20),
        7: (1.9, 5.3, -44),
        8: (2.3, 5.25, -6),
        9: (2.75, 5.0, 36),
        10: (2.45, 4.35, 4),
        11: (1.95, 3.8, -44),
        12: (2.35, 3.1, -4),
        13: (2.75, 2.35, 34),
        14: (2.55, 1.7, 8),
    }
    for i in range(4, 15):
        x, z, deg = drift[i]
        out[i]["plume"] = wafted(x, -0.3, z, deg)
    out[15]["plume"] = made[15]["pans"][1] @ UPRIGHT
    return out


def fall(i):
    return dict(falls()[i])


STUFFS = {
    **small.STUFFS,
    "cobalt": stuff((214, 42, 58), (68, 6, 20), 1.0, 0.45),
    "ruby": stuff((60, 196, 160), (8, 58, 52), 1.0, 0.2, 0.8),
    "iris": stuff((52, 150, 120), (8, 50, 40), 1.0, 0.0, 0.7),
    "baize": stuff((40, 88, 82), (10, 26, 30), 1.0, 0.55, 0.8),
    "velvet": stuff((132, 112, 226), (30, 18, 80), 1.0, 0.36),
    "glass": stuff((168, 226, 224), (22, 66, 78), 0.95, 0.26, 0.8),
    "glass2": stuff((128, 204, 210), (18, 58, 72), 1.0, 0.3, 0.8),
    "glint": stuff((255, 255, 250), (120, 160, 170), 0.2, 0.0, 0.0, True),
}

FOES = {
    "balance_boss": dict(make=last, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(88, 26, 40), stuffs=STUFFS, boss=True, **VIEW)
}
