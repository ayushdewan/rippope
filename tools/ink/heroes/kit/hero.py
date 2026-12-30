"""Kit Langton: big dark curls, red round spectacles, an orb like an armillary sphere, and a staff with a red glass head. See ../HOWTO.md.

Every part is a picture in parts/, cut and made whole by cut/. A figure is put together from them for each frame, so that an arm of one
painting can hang on the body of another."""
import functools
import math

from puppet import *

PREFIX, SOURCE = "kit_", "kit"


# The checks of his shirt are small marks too, and are kept as they are painted.
CHECKS = ("upper_n", "upper_f")
ALL = [(0, 0), (688, 0), (688, 1024), (0, 1024)]


# His curls are nearly black in the paintings, and the head is what makes him Kit, so it keeps more of the painting's own shading.
CURLS = {"lift": 0.0, "vivid": 1.0, "model": 0.5, "bold": 0.75}
SINGLE = {**CURLS, "bold": 1.0}


def part(name, *bones, **ink):
    kind = name.partition("_")[2]
    ink = {**(CURLS if kind in ("head", "bare") else {}), **ink}
    return Layer(kind, picture=f"parts/{name}.png", bones=list(bones), ink=ink, detail=[ALL] if kind in CHECKS else [])


HEAD = ["neck-head", "neck-face", "ht", "hb", "hf", "hq"]
UPPER_L, FORE_L, CUFF_L = ["sh_l-el_l"], ["el_l-ha_l", "ha_l-fi_l"], ["sh_l-el_l", "el_l-ha_l"]
UPPER_R, FORE_R, CUFF_R = ["sh_r-el_r"], ["el_r-ha_r"], ["sh_r-el_r", "el_r-ha_r"]
OWN = dict(face="head", ht="head", hb="head", hf="head", hq="head", fi_l="ha_l", ap0="hips", ap1="ap0", ap2="ap1", tn0="hips", tn1="tn0", tn2="tn1", tf0="hips", tf1="tf0",
           sc0="hips", sc1="sc0")
CLOTH = ["hips-ap0", "ap0-ap1", "ap1-ap2", "hips-tn0", "tn0-tn1", "tn1-tn2", "hips-tf0", "tf0-tf1", "sc0-sc1"]

IDLE = Drawing(
    "idle", "kit/tier1_idle.png", foot=(293, 1012),
    joints=dict(
        hips=(290, 440), chest=(285, 300), neck=(285, 185), head=(280, 60), face=(318, 125), ht=(282, 28), hb=(196, 110), hf=(362, 85), hq=(214, 48),
        sh_l=(196, 232), el_l=(203, 350), ha_l=(345, 303), fi_l=(418, 275), sh_r=(345, 240), el_r=(405, 378), ha_r=(540, 340),
        hip_l=(235, 480), kn_l=(150, 715), an_l=(122, 845), to_l=(125, 1000), hip_r=(345, 480), kn_r=(388, 700), an_r=(392, 838), to_r=(470, 960),
        tn0=(195, 545), tn1=(130, 605), tn2=(117, 670), tf0=(388, 465), tf1=(430, 575), ap0=(285, 450), ap1=(272, 580), ap2=(265, 700), sc0=(185, 445), sc1=(168, 555)),
    parent=OWN,
    layers=[
        part("idle_cuff_n", *CUFF_L), part("idle_fore_n", *FORE_L), part("idle_upper_n", *UPPER_L), part("idle_head", *HEAD),
        part("idle_torso", "hips-chest", "chest-neck", "chest-sh_l", "chest-sh_r"),
        part("idle_grip", *FORE_R), part("idle_cuff_f", *CUFF_R), part("idle_fore_f", *FORE_R), part("idle_upper_f", *UPPER_R),
        part("idle_scroll", "sc0-sc1"), part("idle_apron", "hips-ap0", "ap0-ap1", "ap1-ap2"),
        part("idle_boot_n", "an_l-to_l"), part("idle_leg_n", "hip_l-kn_l", "kn_l-an_l"), part("idle_boot_f", "an_r-to_r"), part("idle_leg_f", "hip_r-kn_r", "kn_r-an_r"),
        part("idle_tail_n", "tn0-tn1", "tn1-tn2"), part("idle_tail_f", "tf0-tf1"),
    ])
ARMS = [("upper_n", UPPER_L, {}), ("cuff_n", CUFF_L, {}), ("fore_n", FORE_L, {}), ("upper_f", UPPER_R, {}), ("cuff_f", CUFF_R, {}), ("fore_f", FORE_R, {}), ("grip", FORE_R, {}), ("head", HEAD, {})]


def figure(name, *without):
    """The layers of a painting whose body is one part."""
    front = {k: part(f"{name}_{k}", *bones, **ink) for k, bones, ink in ARMS if k not in without}
    order = ["head", "cuff_n", "fore_n", "upper_n", "grip", "cuff_f", "fore_f", "upper_f"]
    return [front[k] for k in order if k in front] + [part(f"{name}_body", *TORSO[:2], "chest-sh_l", "chest-sh_r", *LEGS, *CLOTH)]


CAST = Drawing(
    "cast", "kit/tier1_cast.png", foot=(324, 962), size=1.05,
    joints=dict(
        hips=(280, 500), chest=(275, 400), neck=(262, 292), head=(245, 175), face=(275, 245), ht=(245, 148), hb=(172, 225), hf=(320, 190), hq=(188, 172),
        sh_l=(190, 325), el_l=(272, 338), ha_l=(350, 275), fi_l=(395, 225), sh_r=(335, 340), el_r=(412, 352), ha_r=(505, 320),
        hip_l=(235, 560), kn_l=(130, 720), an_l=(98, 820), to_l=(75, 945), hip_r=(345, 560), kn_r=(460, 700), an_r=(500, 820), to_r=(575, 940),
        tn0=(160, 600), tn1=(85, 640), tn2=(97, 695), tf0=(365, 535), tf1=(440, 610), ap0=(275, 510), ap1=(265, 640), ap2=(255, 745), sc0=(160, 505), sc1=(145, 595)),
    parent=OWN, layers=figure("cast"))
VIC = Drawing(
    "vic", "kit/tier1_victory.png", foot=(322, 1005), size=1.15,
    joints=dict(
        hips=(322, 490), chest=(318, 400), neck=(298, 290), head=(285, 190), face=(310, 235), ht=(275, 160), hb=(212, 240), hf=(342, 215), hq=(225, 185),
        sh_l=(245, 360), el_l=(160, 405), ha_l=(138, 330), fi_l=(155, 300), sh_r=(372, 325), el_r=(455, 270), ha_r=(525, 195),
        hip_l=(270, 545), kn_l=(205, 740), an_l=(178, 845), to_l=(170, 990), hip_r=(365, 545), kn_r=(405, 740), an_r=(425, 845), to_r=(490, 960),
        tn0=(240, 580), tn1=(180, 640), tn2=(190, 700), tf0=(405, 510), tf1=(430, 600), ap0=(322, 500), ap1=(315, 610), ap2=(305, 725), sc0=(230, 510), sc1=(215, 600)),
    parent=OWN, layers=figure("vic"))
HURT = Drawing(
    "hurt", "kit/tier1_hurt.png", foot=(244, 985), size=0.98,
    joints=dict(
        hips=(305, 450), chest=(285, 340), neck=(235, 235), head=(195, 110), face=(225, 175), ht=(195, 80), hb=(116, 165), hf=(282, 130), hq=(135, 105),
        sh_l=(170, 275), el_l=(150, 350), ha_l=(262, 300), fi_l=(310, 255), sh_r=(310, 230), el_r=(400, 350), ha_r=(462, 465),
        hip_l=(260, 520), kn_l=(205, 690), an_l=(135, 830), to_l=(90, 965), hip_r=(350, 520), kn_r=(455, 650), an_r=(370, 820), to_r=(380, 935),
        tn0=(160, 560), tn1=(65, 620), tn2=(80, 670), tf0=(375, 470), tf1=(430, 550), ap0=(305, 460), ap1=(290, 590), ap2=(270, 700), sc0=(170, 445), sc1=(160, 545), sp0=(219, 182), sp1=(249, 169)),
    parent={**OWN, "sp0": "head", "sp1": "sp0"}, layers=[part("hurt_specs", "sp0-sp1"), part("hurt_bare", *HEAD)] + figure("hurt", "grip", "head"))
LAUGH = Drawing("laugh", "kit/tier1_victory.png", foot=VIC.foot, size=1.25, joints={k: VIC.joints[k] for k in ("neck", "head", "face", "ht", "hb", "hf", "hq")}, parent=OWN,
                layers=[part("vic_head", *HEAD)])
STAFF = Drawing("staff", "kit/tier1_idle.png", foot=(540, 340), joints=dict(tip=(588, 135), butt=(470, 775)), layers=[part("idle_staff", "tip-butt")])
ORB = Drawing("orb", "kit/tier1_idle.png", foot=(439, 193), joints=dict(mid=(439, 193), top=(437, 100)),
              layers=[part("orb_ring", "mid-top"), part("orb_glass", "mid-top", wide=0.0), part("orb_glow", "mid-top")])
DRAWINGS = {"idle": IDLE, "cast": CAST, "vic": VIC, "hurt": HURT, "laugh": LAUGH, "staff": STAFF, "orb": ORB}


# Putting a figure together -------------------------------------------------------------------------------------------------------------------

def orb(x, y, turn=0.0, spin=0.0, glow=0.9, wisps=0.55):
    """The orb at a place, from back to front. `turn` tilts all of it and `spin` turns its two bands, in degrees; half a turn looks the same."""
    a = math.radians(turn)
    p = ORB.pose()
    p.at = {"mid": (x, y), "top": (x + 28.4 * math.sin(a), y - 28.4 * math.cos(a))}
    back, front = [], []
    for axis, start, r in ((0, 20.0, 17.0), (1, 65.0, 15.6)):
        wide_open = math.sin(math.radians(spin * (1 if axis == 0 else -1) + start))
        for half, into in ((-1, back), (1, front)):
            pts = []
            for i in range(25):
                b = math.pi * i / 24
                u, v = r * math.cos(b), half * r * math.sin(b) * wide_open
                u, v = (u, v) if axis == 0 else (v, u)
                pts.append((x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)))
            for wide, color in ((4.4, (34, 18, 13)), (2.8, (188, 122, 38)), (0.9, (246, 206, 118))):
                into.append(Smear([(*q, wide) for q in pts], color, 1.0))
    # Wisps of red light go round it.
    for k in (0, 1):
        begin = spin + 180 * k + 30
        pts = []
        for i in range(15):
            b = math.radians(begin + 9 * i)
            u, v = 27.5 * math.cos(b), 13.0 * math.sin(b)
            pts.append((x + 0.88 * u - 0.47 * v, y + 0.47 * u + 0.88 * v, 0.4 + 2.4 * math.sin(math.pi * i / 14)))
        (front if math.sin(math.radians(begin + 63)) > 0 else back).append(Smear(pts, (226, 58, 70), wisps))
    return [p.copy().show("glow").fade("glow", glow), p.copy().show("ring"), *back, p.copy().show("glass"), *front]


def staff(hand, tilt, slide=0.0):
    """The staff in a hand, `tilt` degrees clockwise from upright. `slide` moves the hand toward its foot."""
    p = STAFF.pose()
    a = math.radians(tilt)
    for j, d in (("tip", -64.4 - slide), ("butt", 134.7 - slide)):
        p.at[j] = (hand[0] - d * math.sin(a), hand[1] + d * math.cos(a))
    return p


FACE = {"hurt": ("bare", "specs")}


class Shot:
    """One frame before it is put together: the pose of the body, and what the arms, the head, the staff and the orb do."""

    def __init__(self, body, near, orb, far=None, tilt=10.6, slide=0.0, near_from=None, head=None, over=(), under=(), wrist=0.0, hug=False):
        self.body, self.near, self.orb, self.far, self.tilt, self.slide = body, near, orb, far or body.at["ha_r"], tilt, slide
        self.near_from, self.over, self.under, self.wrist, self.hug = near_from or body.drawing, list(over), list(under), wrist, hug
        d = head or (LAUGH if body.drawing is VIC else body.drawing)
        self.head = body.copy() if d is body.drawing else self.other_head(d)

    def other_head(self, d):
        """The head of another painting on this neck, leaning as this one does."""
        q, b = d.pose(), self.body
        lean = lambda at: math.degrees(math.atan2(at("head")[0] - at("neck")[0], at("neck")[1] - at("head")[1]))  # noqa: E731
        a = lean(b.at.get) - lean(b.rest)
        x, y = b.at["neck"]
        q.shift("neck", x - q.at["neck"][0], y - q.at["neck"][1])
        return q.turn("head", a)

    def arm(self, d, side, hand, wrist=0.0):
        q, sh, ha = d.pose(), f"sh_{side}", f"ha_{side}"
        x, y = self.body.at[sh]
        q.shift(sh, x - q.at[sh][0], y - q.at[sh][1])
        q.reach(ha, *hand)
        if wrist and side == "l":
            q.turn("fi_l", wrist)
        return q

    def frame(self):
        b, d = self.body, self.body.drawing
        near = self.arm(self.near_from, "l", self.near, self.wrist)
        far = self.arm(d, "r", self.far)
        rod = staff(self.far, self.tilt, self.slide)
        ball = orb(*self.orb)
        out = [*self.under] + ([] if self.hug else ball)
        if d is IDLE:
            out += [b.copy().show("tail_f", "tail_n", "leg_f", "boot_f", "leg_n", "boot_n", "apron", "scroll"), far.copy().show("upper_f", "fore_f", "cuff_f"), rod, far.copy().show("grip"),
                    b.copy().show("torso"), self.head.copy().show(*FACE.get(self.head.drawing.name, ("head",))), near.show("upper_n", "fore_n", "cuff_n")]
            if self.hug:
                out[-1:-1] = ball
        else:
            sleeve, hand = (("upper_f",), ("fore_f", "cuff_f")) if d is HURT else (("upper_f", "fore_f", "cuff_f"), ("grip",))
            out += [far.copy().show(*sleeve), b.copy().show("body"), rod, far.copy().show(*hand)]
            out += (ball if self.hug else []) + [near.show("upper_n", "fore_n", "cuff_n"), self.head.copy().show(*FACE.get(self.head.drawing.name, ("head",)))]
        return Frame(*out, *self.over)


CLOTHS = [["tn1", "tn2"], ["tf1"], ["ap1", "ap2"], ["sc1"]]


def late(things, chains, far, stiff, damp, seconds, loop):
    """trail(), but nothing gets further than about `far` from its place: curls are short, however fast he is."""
    names = [j for c in chains for j in c]
    goals = [{j: t.at[j] for j in names if j in t.at} for t in things]
    trail(things, chains, stiff=stiff, damp=damp, seconds=seconds, loop=loop)
    for t, goal in zip(things, goals):
        for j, (x, y) in goal.items():
            dx, dy = t.at[j][0] - x, t.at[j][1] - y
            d = math.hypot(dx, dy)
            k = far * math.tanh(d / far) / d if d > 1e-6 else 0.0
            t.at[j] = (x + dx * k, y + dy * k)


def runs(shots, what):
    """The stretches of a clip that show the same drawing."""
    begin = 0
    for i in range(1, len(shots) + 1):
        if i == len(shots) or what(shots[i]).drawing is not what(shots[begin]).drawing:
            yield begin, i
            begin = i


def swung(shots, seconds, loop=False, cloth=(70, 7), curls=(160, 9), begin=None, end=None):
    """Lets cloth and curls come after the body. `begin` and `end` are the finished shots of the clips before and after this one: the first and the last
    frame take their swing, and the frames next to them lead into it, so that nothing jumps where one clip follows another."""
    for what, chains, far, (stiff, damp) in ((lambda s: s.body, CLOTHS, 11.0, cloth), (lambda s: s.head, [["ht"], ["hb"], ["hf"], ["hq"]], 4.5, curls)):
        names, calm = [j for c in chains for j in c], [dict(what(s).at) for s in shots]
        for a, b in runs(shots, what):
            late([what(s) for s in shots[a:b]], chains, far, stiff, damp, seconds, loop and b - a == len(shots))
        for edge, other, step in ((0, begin, 1), (len(shots) - 1, end, -1)):
            if other is None:
                continue
            for n, share in enumerate((1.0, 0.6, 0.25)):
                i = edge + step * n
                p = what(shots[i])
                if p.drawing is not what(other).drawing:
                    break
                for j in names:
                    if j in p.at:
                        goal = [calm[i][j][k] + what(other).at[j][k] - calm[edge][j][k] for k in (0, 1)]
                        p.at[j] = tuple(p.at[j][k] + (goal[k] - p.at[j][k]) * share for k in (0, 1))
    return shots


def finish(shots, seconds, **how):
    return [s.frame() for s in swung(shots, seconds, **how)]


def sweep(a, b, c, wide, color=(206, 52, 60), strong=0.55):
    """A stroke that swings from a to c past b and grows on the way."""
    pts = []
    for i in range(17):
        u = i / 16
        x, y = ((1 - u) ** 2 * a[n] + 2 * u * (1 - u) * b[n] + u * u * c[n] for n in (0, 1))
        pts.append((x, y, max(wide * u ** 0.8, 0.3)))
    return Smear(pts, color, strong)


GLOW, HOT = (206, 52, 60), (250, 196, 170)


def spot(i, *keys):
    """A place over time: keys are (time, (x, y)) or (time, (x, y), ease)."""
    return tuple(track(i, *[(k[0], k[1][n], *k[2:]) for k in keys]) for n in (0, 1))


# The clips ----------------------------------------------------------------------------------------------------------------------------------

PALM, OPEN, REST_ORB = (15.9, -216.7), (75.5, -205.4), (44.6, -250.4)            # idle: near hand, far hand, orb
CLAW, HOLD, READY_ORB = (8.3, -220.5), (58.1, -206.1), (38.5, -251.0)            # ready to fight


def standing(i):
    """Idle at frame i of 20. He takes one breath and flicks the orb up with his fingers once. The clip shows five pictures a second, so the body, the
    apron and the staff all but stand still, and the play is in the hand and the orb."""
    t = i / 20
    p = IDLE.pose()
    breath, late, sway = wave(t, 1), wave(t, 1, 0.08), wave(t, 1, 0.2)
    p.shift("chest", 0.35 * sway, -0.9 * breath)
    p.shift("sh_l", 0.0, -0.35 * late).shift("sh_r", 0.0, -0.35 * late)
    # He looks at the orb, and follows it when it hops.
    hop = track(i, (9, 0), (10, 3.0), (12, -15, quick), (13, -13), (15, 2, gather), (16.5, -1.5), (18, 0))
    p.turn("head", 0.5 * wave(t, 1, 0.2) + track(i, (9, 0), (10, 1.0), (12, -3.0), (15, 1.0), (18, 0)))
    flick = track(i, (8, 0), (10, 9), (11, -16, quick), (13, -9), (15, 7, gather), (18, 0))
    toy = 4.0 * wave(t, 2, 0.05)
    hand = (PALM[0] + 0.5 * sway, PALM[1] - 0.7 * late + track(i, (8, 0), (10, 3.5), (11, -4, quick), (15, 3, gather), (18, 0)))
    ball = (REST_ORB[0] + 0.8 * wave(t, 1, 0.1), REST_ORB[1] - 1.3 * wave(t, 2, 0.2) + hop, 2.0 * wave(t, 1, 0.3), 9.0 * i)
    return Shot(p, hand, ball, far=(OPEN[0] + 0.2 * sway, OPEN[1] - 0.3 * late), tilt=10.6, wrist=toy * track(i, (8, 1), (9, 0), (17, 0), (18, 1)) + flick)


@functools.cache
def resting():
    return swung([standing(i) for i in range(20)], 0.2, loop=True, cloth=(16, 3.0), curls=(22, 3.2))


def idle():
    return [s.frame() for s in resting()]


def guard(hips=(0.0, 0.0), chest=0.0, head=0.0, foot=(0.0, 0.0)):
    """The fighting stance, crouched and wide."""
    p = CAST.pose()
    p.shift("hips", *hips).turn("chest", chest).turn("head", head)
    return p.shift("an_r", *foot)


WIND = {"near_from": VIC}


def pitching(i):
    """Frame i of the throw, 0 to 16. He lets the orb hop on his fingers, winds up like a pitcher with a knee in the air, throws it at the foe,
    leans after it, and calls it back into his hand."""
    hips = (track(i, (0, 0), (1, -2), (3, -15, quick), (4, 2, gather), (5, 17), (8, 14), (12, 3), (13, -3, quick), (16, 0)),
            track(i, (0, 0), (1, 5), (3, -5, quick), (5, 9, gather), (8, 6), (12, 1), (13, 4, quick), (16, 0)))
    chest = track(i, (0, 0), (1, 2), (3, -13, quick), (5, 13, gather), (8, 10), (12, 0), (13, -3, quick), (16, 0))
    foot = (track(i, (0, 0), (1, 0), (2, -16), (3, -26), (4.4, 10, gather), (9, 6), (11, 0)), track(i, (0, 0), (1, 0), (2, -20), (3, -34), (4.4, 0, gather)))
    p = guard(hips, chest, track(i, (0, 0), (1, 3), (3, 6), (5, -9, gather), (8, -7), (13, 3), (16, 0)), foot)
    x, y = p.at["sh_l"]
    ball = spot(i, (0, READY_ORB), (1, (31, -233)), (2, (-62, -273), quick), (3, (-97, -254)), (4, (12, -297), gather), (5, (84, -214), gather), (6, (118, -190)), (7, (120, -185)), (8, (120, -185)),
                (9, (116, -216)), (10, (104, -256)), (11, (81, -285)), (12, (55, -282)), (13, (36, -243), gather), (14, (38, -254), quick), (16, READY_ORB))
    turn = track(i, (0, 0), (2, -20), (3, -34), (5, 40, gather), (7, 58), (8, 62), (13, -8), (14, 6), (16, 0))
    spin = track(i, (0, 0), (3, 60), (5, 180, gather), (8, 400), (13, 690), (16, 720))
    near = {}
    if 2 <= i <= 3:
        hand, near = spot(i, (2, (x - 38, y - 22)), (3, (x - 52, y - 2))), WIND
    elif i == 4:
        hand, near = (x + 26, y - 46), {"near_from": IDLE}
    elif 5 <= i <= 11:
        hand = spot(i, (5, (x + 75, y - 14)), (6, (x + 76, y - 8)), (8, (x + 70, y - 9)), (9, (x + 70, y - 14)), (10, (x + 58, y - 26)), (11, (x + 54, y - 24)))
        near = {"near_from": IDLE}
    else:
        hand = spot(i, (0, CLAW), (1, (5, -207)), (12, (14, -230)), (13, (7, -214), gather), (14, (9, -223)), (16, CLAW))
    wrist = track(i, (0, 0), (1, 10), (2, 0), (4, -20), (5, 22), (8, 10), (9, 16), (10, -22), (11, 6), (12, -10), (13, 12), (16, 0))
    # The other arm leads the way like a catcher's glove, and is pulled in for the throw.
    far = spot(i, (0, HOLD), (1, (57, -201)), (3, (57, -222), quick), (5, (43, -188), gather), (8, (47, -190)), (12, (58, -206)), (16, HOLD))
    tilt = track(i, (0, 35.5), (1, 38), (3, 56, quick), (5, 2, gather), (6, -3), (8, 4), (13, 40), (14, 33), (16, 35.5))
    over, under = [], []
    if i == 4:
        under = [Smear(arc(-28, -240, 62, 205, 300, 20), (206, 52, 60), 0.5), Smear(arc(-28, -240, 60, 215, 302, 6), (250, 196, 170), 0.6)]
    if i == 5:
        under = [sweep((-18, -298), (56, -296), (84, -214), 26), sweep((-4, -294), (56, -290), (82, -218), 7, HOT, 0.7)]
    if i == 6:
        under = [sweep((56, -238), (88, -214), (118, -190), 24), sweep((64, -232), (90, -211), (114, -193), 7, HOT, 0.7)]
    if i in (7, 8):
        long = 20 if i == 7 else 13
        over = [Smear([(120 + 17 * math.cos(a), -184 + 17 * math.sin(a), 3.2), (min(120 + (17 + long) * math.cos(a), 146), -184 + (17 + long) * math.sin(a), 0.4)], (255, 214, 150), 0.8 if i == 7 else 0.45)
                for a in (math.radians(d) for d in (-118, -70, -25, 28, 75, 124))]
    if i in (9, 10, 11):
        # It comes home on a thread of light.
        under = [Smear([(*ball, 0.6), ((ball[0] + hand[0] + 22) / 2, min(ball[1], hand[1]) - 10, 2.2), (hand[0] + 24, hand[1] - 14, 0.8)], (236, 84, 92), 0.55)]
    return Shot(p, hand, (*ball, turn, spin), far=far, tilt=tilt, wrist=wrist, over=over, under=under, **near)


@functools.cache
def throwing():
    return swung([pitching(i) for i in range(16)], 0.048, loop=True)


def combat():
    return [s.frame() for s in throwing()]


def mix(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b))


def entering(i):
    """Frame i of 12 from idle to the fight: he flips the orb up, drops into his stance under it, and has it back on his fingers."""
    a, b = standing(0), pitching(0)
    if i == 0:
        return a
    if i == 11:
        return b
    ball = spot(i, (0, a.orb[:2]), (1.2, (44, -243)), (4.6, (41, -312), quick), (8.8, (37, -242), gather), (11, b.orb[:2], quick))
    ball = (*ball, track(i, (0, a.orb[2]), (4.6, -14), (8.8, 8), (11, 0)), track(i, (0, 0), (11, 360)))
    step = (0.0, -9.0 * math.sin(math.pi * min(max((i - 2) / 4, 0), 1)))
    look = track(i, (0, 0), (1, 2), (4, -9), (8.8, 5), (11, 0))
    if i <= 4:
        p = between(a.body, b.body, track(i, (0, 0), (1.2, -0.10), (4, 0.42), (5, 0.7)))
        p.shift("hips", 0.0, track(i, (0, 0), (1.2, 5), (3, -4), (4, 0))).turn("head", look).shift("an_r", *step)
        hand = spot(i, (0, a.near), (1.2, (15, -209)), (2.4, (19, -233), quick), (4, (13, -226)))
        return Shot(p, hand, ball, far=spot(i, (0, a.far), (4, (72, -208))), tilt=track(i, (0, a.tilt), (2, 4), (4, 30, gather)), wrist=track(i, (0, 0), (1.2, 10), (2.4, -18, quick), (4, -6)))
    p = between(b.body, a.body, track(i, (5, 0.26), (7, -0.05), (11, 0)))
    p.shift("hips", 0.0, track(i, (5, -2), (8.8, 7), (11, 0))).turn("head", look).shift("an_r", *step)
    hand = spot(i, (5, (12, -232)), (7, (14, -236)), (8.8, (7, -211), gather), (11, b.near))
    return Shot(p, hand, ball, far=spot(i, (5, (66, -210)), (7, (60, -204)), (11, b.far)), tilt=track(i, (5, 43), (7, 50), (9, 32), (11, b.tilt)), wrist=track(i, (5, 0), (7, -8), (8.8, 12), (11, 0)))


def combat_enter():
    return finish([entering(i) for i in range(12)], 0.03, cloth=(120, 10), begin=resting()[0], end=throwing()[0])


def near_side(x, tilt, slide):
    """As far as the staff may slip through his hand at x without leaving the picture."""
    s = math.sin(math.radians(tilt))
    return min(slide, max((139.0 - x) / s - 72.0, 0.0)) if s > 0.05 else slide


def failing(i):
    """Frame i of 20. The orb hops too high; it comes down on his forehead and knocks the spectacles askew (09); he lunges, catches it against his
    stomach, and stands up as if nothing had been."""
    a, z = pitching(0), standing(0)
    if i == 0:
        return a
    if i == 19:
        return z
    ball = spot(i, (0, a.orb[:2]), (0.7, (37, -243)), (3.2, (30, -314), quick), (6, (20, -257), gather), (7.4, (41, -277), quick), (9, (51, -260)), (10, (54, -240)), (11, (48, -206), gather),
                (12, (18, -176)), (13, (17, -172)), (14, (20, -178)), (15, (34, -214)), (16.4, (43, -268), quick), (18, (45, -246), gather), (19, z.orb[:2]))
    ball = (*ball, track(i, (0, 0), (3, -20), (6, -8), (7, 24), (9, 37), (11, 70), (12, 96), (13.5, 88), (16, 10), (19, z.orb[2])), track(i, (0, 0), (6, 200), (9, 330), (12, 400), (15, 420), (19, 540)))
    tilt = track(i, (0, 35.5), (2, 26), (4, 52), (6, 128, gather), (7, 153), (9, 147), (12, 142), (13, 138), (14, 78), (15, 24), (16.4, 4), (17.6, 13), (19, z.tilt))
    far = spot(i, (0, a.far), (2, (57, -212)), (4, (62, -196)), (5, (69, -180)), (6, (70, -163)), (7.2, (70, -150)), (9, (65.3, -155.8)), (12, (58, -150)), (13, (59, -153)), (15, (74, -192)), (17, (76, -207)), (19, z.far))
    slide = near_side(far[0], tilt, track(i, (4, 0), (7, 74), (12, 70), (13, 55), (14, 8), (15, 0)))
    if i <= 4:
        p = guard((track(i, (0, 0), (2, 3), (4, -5)), track(i, (0, 0), (0.7, 5), (2.4, -7, quick), (4, 0))), track(i, (0, 0), (2.4, -4), (4, -9)), track(i, (0, 0), (0.7, 4), (3, -15), (4, -13)))
        hand = spot(i, (0, a.near), (0.7, (7, -211)), (2, (12, -243), quick), (3, (19, -246)), (4, (8, -240)))
        return Shot(p, hand, ball, far=far, tilt=tilt, slide=slide, wrist=track(i, (0, 0), (0.7, 12), (2, -14), (3, 14), (4, -12)))
    if i <= 14:
        p = between(HURT.pose(), guard(), track(i, (5, 0.40), (6, 0.12), (7, -0.07, quick), (9, 0)))
        p.shift("hips", track(i, (6, 0), (7, -5), (9, 0), (11, 13), (12, 4), (14, 0)), track(i, (6, 0), (7, 2), (9, 0), (11, 9), (12, 16, gather), (13, 14), (14, 5)))
        p.turn("chest", track(i, (6, 0), (7, -5, quick), (9, 0), (11, 15), (12, 20), (13, 18), (14, 8))).turn("head", track(i, (5, 6), (6, 2), (7, -9, quick), (9, 0), (11, -4), (12, 12), (13, 9), (14, 0)))
        ask = track(i, (5, 0), (6, 3), (7, 20, quick), (9, 15), (14, 13))
        p.turn("sp1", ask, about="sp0").shift("sp0", 0.05 * ask, 0.12 * ask)
        x, y = p.at["sh_l"]
        at9 = HURT.world(HURT.joints["ha_l"])
        if i >= 10:
            # Caught in the crook of his arm, against the chest, with a knee bent under it.
            hand = spot(i, (10, (x + 66, y - 6)), (11, (x + 66, y + 14)), (12, (x + 47, y + 35), gather), (13, (x + 46, y + 38)), (14, (x + 45, y + 27)))
            if i >= 12:
                ball = (x + track(i, (12, 42), (13, 41), (14, 45)), y + track(i, (12, 16), (13, 20), (14, 4)), *ball[2:])
            return Shot(p, hand, ball, far=far, tilt=tilt, slide=slide, near_from=IDLE, wrist=track(i, (10, 8), (11, -4), (12, -22), (13, -26), (14, -10)), hug=i >= 12)
        over = []
        if i == 6:
            over = [Smear([(7 + 8 * math.cos(b), -258 + 8 * math.sin(b), 2.6), (7 + 22 * math.cos(b), -258 + 22 * math.sin(b), 0.4)], (255, 220, 160), 0.85) for b in (math.radians(d) for d in (-165, -125, -88, -50))]
        return Shot(p, mix((16, -234), at9, track(i, (5, 0), (7, 1.12, quick), (9, 1))), ball, far=far, tilt=tilt, slide=slide, wrist=track(i, (5, -10), (7, 8), (9, 0)), over=over)
    p = between(z.body, HURT.pose(), track(i, (15, 0.32), (16.4, -0.06, quick), (18, 0)))
    p.shift("hips", 0.0, track(i, (15, 4), (16.4, -2), (18, 0))).turn("chest", track(i, (15, 5), (16.4, -3), (18, 0))).turn("head", track(i, (15, 5), (16, -6), (17, 3), (18, -1), (19, 0)))
    hand = spot(i, (15, (17, -200)), (16.4, (19, -229), quick), (18, (15, -212)), (19, z.near))
    return Shot(p, hand, ball, far=far, tilt=tilt, slide=slide, wrist=track(i, (15, 12), (16.4, -16, quick), (18, 8), (19, z.wrist)))


def failure():
    return finish([failing(i) for i in range(20)], 0.09, begin=throwing()[0], end=resting()[0])


def rejoicing(i):
    """Frame i of 20. He tosses the orb over his head, hops, twirls the staff and holds it high while the orb comes to rest on his fist (09); then he takes
    a bow, and so does the orb."""
    a, z = pitching(15), standing(0)
    if i == 0:
        return a
    if i == 19:
        return z
    ball = spot(i, (0, a.orb[:2]), (1.6, (35, -236)), (4.6, (-12, -335), quick), (6, (-42, -321)), (8, (-59, -292), gather), (9, (-57, -302)), (11, (-57, -298)), (12.6, (-36, -322)), (14, (-16, -319)), (15, (-16, -318)),
                (16.4, (16, -321)), (18, (45, -245), gather), (19, z.orb[:2]))
    ball = (*ball, track(i, (0, a.orb[2]), (3, -48), (4.8, -74), (6, -58), (8, 6), (11, -4), (14, 38), (15, 36), (17, 0), (19, z.orb[2])), track(i, (0, -22.5), (8, 540), (12, 630), (19, 900)))
    if i <= 2:
        p = guard((track(i, (0, 0), (2, -3)), track(i, (0, 0), (1.6, 11), (2, 9))), track(i, (0, 0), (2, 5)), track(i, (0, 0), (2, -4)))
        return Shot(p, spot(i, (0, a.near), (1.6, (4, -205)), (2, (8, -214))), ball, far=spot(i, (0, a.far), (2, (56, -193))), tilt=track(i, (0, a.tilt), (2, 20)), wrist=track(i, (0, a.wrist), (1.6, 14), (2, 4)))
    if i <= 11:
        p = between(VIC.pose(), guard(), track(i, (3, 0.16), (5, 0, quick)))
        up = track(i, (3, 0), (4.6, -15, quick), (6, 0, gather))
        p.shift("hips", 0.0, up + track(i, (4, 0), (6.4, 7), (8, -3), (9, 0), (10, 2), (11, 0))).shift("an_l", 0.0, up).shift("an_r", 0.0, up * 1.15)
        p.turn("chest", track(i, (3, 4), (6, -2), (8, -4), (9, -2), (10, -4), (11, -1))).turn("head", track(i, (3, 5), (6, -5), (8, -7), (9, -2), (10, -7), (11, -1)))
        tilt = track(i, (3, 50), (4, 135), (5, 228), (6, 312), (7, 364, quick), (8, 376), (9, 370), (10, 373), (11, 369))
        slide = track(i, (3, 10), (4, 35), (5, 35), (6, 24), (7, -6), (8, -10))
        far = spot(i, (3, (71, -257)), (4, (71, -264)), (5, (73, -265)), (6, (70, -276)), (8, (72, -289)), (9, (71, -282)), (10, (72, -287)), (11, (70, -280)))
        fist = spot(i, (3, (-66, -204)), (4, (-64, -212)), (6, (-62, -220)), (8, (-65, -246), quick), (9, (-64, -236)), (10, (-65, -245)), (11, (-64, -238)))
        under = []
        if 4 <= i <= 6:
            for end, r in ((-90, 92), (90, 92)):
                c = tilt + end
                under += [Smear(arc(*far, r, c - 78, c - 4, 13), GLOW if end < 0 else (190, 130, 60), 0.42), Smear(arc(*far, r, c - 60, c - 4, 4), HOT, 0.6)]
        return Shot(p, fist, ball, far=far, tilt=tilt, slide=slide, under=under)
    p = between(z.body, VIC.pose(), track(i, (12, 0.25), (13, 0)))
    p.shift("hips", track(i, (12, -2), (14, -9), (15, -9), (17, 0)), track(i, (12, 0), (14, 4), (15, 4), (17, -1), (18, 0)))
    p.turn("chest", track(i, (12, 5), (14, 31), (15, 30), (17.2, -2), (18.4, 0))).turn("head", track(i, (12, 0), (14, 13), (15, 15), (17.2, -5), (18.4, 0)))
    x, y = p.at["sh_l"]
    hand = spot(i, (12, (-2, -222)), (13.6, (26, -198)), (15, (26, -197)), (17, (19, -226)), (18, (15, -211)), (19, z.near))
    return Shot(p, hand, ball, far=spot(i, (12, (74, -224)), (14, (80, -200)), (15, (80, -200)), (17.4, z.far)), tilt=track(i, (12, 14), (14, 5), (15, 5), (17.4, 12), (19, z.tilt)),
                wrist=track(i, (12, 0), (14, 12), (15, 12), (17, -14), (18, 8), (19, z.wrist)))


def celebrate():
    return finish([rejoicing(i) for i in range(20)], 0.09, begin=throwing()[15], end=resting()[0])


CLIPS = {"idle": idle, "combat_enter": combat_enter, "combat": combat, "failure": failure, "celebrate": celebrate}
# The seven single pictures: only the shirt is marked, so that its checks stay.
SINGLES = {
    "tier1_idle": {"ink": SINGLE, "detail": [[(186, 200), (202, 201), (218, 212), (232, 232), (236, 258), (231, 285), (231, 310), (210, 308), (188, 322), (180, 342), (179, 365), (188, 385), (178, 378), (162, 360), (152, 330), (148, 305), (150, 280), (140, 255), (160, 218)], [(357, 320), (382, 315), (413, 333), (413, 343), (403, 357), (398, 380), (397, 393), (385, 405), (372, 390), (357, 367), (357, 347)]]},
    "tier1_cast": {"ink": SINGLE, "detail": [[(190, 287), (198, 290), (212, 297), (233, 302), (258, 301), (243, 313), (238, 337), (247, 360), (240, 362), (210, 370), (197, 390), (180, 385), (160, 367), (148, 340), (150, 313), (155, 297)], [(333, 307), (340, 302), (360, 302), (383, 313), (400, 317), (400, 322), (387, 343), (387, 360), (395, 380), (367, 385), (342, 392), (333, 370), (332, 347)]]},
    "tier1_victory": {"ink": SINGLE, "detail": [[(237, 317), (257, 323), (270, 340), (273, 363), (268, 387), (257, 402), (235, 403), (207, 427), (197, 427), (193, 397), (182, 375), (167, 370), (188, 358), (200, 342), (220, 322)], [(340, 310), (357, 297), (387, 290), (418, 267), (423, 277), (433, 293), (448, 313), (413, 343), (388, 370), (382, 353), (365, 337), (357, 315)]]},
    "tier1_hurt": {"ink": SINGLE, "detail": [[(180, 238), (203, 257), (217, 280), (218, 305), (197, 318), (187, 310), (163, 307), (140, 322), (126, 343), (123, 363), (137, 382), (133, 388), (117, 380), (108, 337), (118, 317), (127, 287), (135, 247), (155, 227), (173, 232)], [(288, 211), (291, 195), (313, 190), (337, 207), (360, 250), (388, 290), (392, 315), (412, 323), (425, 352), (420, 372), (403, 355), (381, 362), (373, 380), (377, 398), (368, 395), (355, 360), (352, 327), (342, 293), (333, 270), (322, 248), (312, 227)]]},
    "tier2_idle": {"ink": SINGLE, "detail": [[(350, 170), (418, 170), (418, 275), (350, 275)]]},
    "tier3_idle": {"ink": SINGLE, "detail": [[(352, 168), (424, 168), (424, 262), (352, 262)]]},
    "tier4_idle": {"ink": SINGLE, "detail": [[(342, 290), (404, 290), (404, 372), (342, 372)]]},
}
