"""Ruslan: a surveyor in a patched coat, with ledgers under one arm, a crab on top of them and brass dividers on his staff. See ../HOWTO.md.

He is exact, dry and unhurried. He measures the foe with the dividers and strikes once; the crab does the fidgeting and the hiding for him.
Only when he has won does he throw up his staff and laugh, and the crab cheers along. All parts are ready pictures in parts/, which
make_parts.py paints: paint.py cuts them out of the paintings along their contours and paints on what lay hidden, and dividers.py paints the
head of the staff from a small model, so that it can turn and open.

Three puppets make up a frame: the man, his staff and the crab. The staff goes where the hand is, the crab where the ledger is.
"""
import pathlib

from puppet import *

PREFIX, SOURCE = "ruslan_", "ruslan"
HERE = pathlib.Path(__file__).resolve().parent
LEG_L, LEG_R = ["hip_l-kn_l", "kn_l-an_l"], ["hip_r-kn_r", "kn_r-an_r"]
CHEST = ["hips-chest", "chest-neck", "chest-sh_l", "chest-sh_r"]
TAIL_L, TAIL_R, TAIL_B = ["hips-tl0", "tl0-tl1", "tl1-tl2"], ["hips-tr0", "tr0-tr1", "tr1-tr2"], ["hips-tb0", "tb0-tb1"]
HANG = dict(tl0="hips", tl1="tl0", tl2="tl1", tr0="hips", tr1="tr0", tr2="tr1", tb0="hips", tb1="tb0", ap0="hips", ap1="ap0", bk0="ha_l", bk1="bk0", fi_a="ha_r", fi_b="ha_r")


# The waistcoat is orange with a woven pattern. The usual hand makes such orange red and washes the pattern away.
WOVEN = dict(ink={"vivid": 1.0}, detail=[[(0, 0), (688, 0), (688, 1024), (0, 1024)]])


# His glasses and the eyes behind them, in each painting. The wash would close them.
GLASSES = {
    "tier1_idle": [(310, 128), (386, 128), (386, 157), (310, 157)],
    "tier1_cast": [(272, 268), (340, 268), (340, 295), (272, 295)],
    "tier1_hurt": [(186, 162), (253, 162), (253, 196), (186, 196)],
    "tier1_victory": [(282, 288), (346, 288), (346, 320), (282, 320)],
    "tier2_idle": [(300, 136), (384, 136), (384, 172), (300, 172)],
    "tier3_idle": [(300, 136), (384, 136), (384, 172), (300, 172)],
    "tier4_idle": [(302, 142), (374, 142), (374, 180), (302, 180)],
}


def layers(drawing, *rows):
    """Layers from back to front, as in the parts files: (name, bones)."""
    def more(name):
        return WOVEN if name == "torso" else {"detail": [GLASSES[f"tier1_{drawing}"]]} if name.startswith("head") else {}
    return [Layer(name, picture=f"parts/{drawing}/{name}.png", bones=bones, spare=name.startswith("head_"), **more(name)) for name, bones in reversed(rows)]


IDLE = Drawing(
    "idle", "ruslan/tier1_idle.png", foot=(300, 1004),
    joints=dict(
        hips=(345, 440), chest=(335, 270), neck=(318, 200), head=(328, 60),
        sh_l=(222, 235), el_l=(140, 365), ha_l=(255, 435), sh_r=(400, 250), el_r=(440, 370), ha_r=(513, 312),
        hip_l=(285, 520), kn_l=(205, 700), an_l=(180, 900), to_l=(180, 990), hip_r=(362, 520), kn_r=(355, 750), an_r=(355, 900), to_r=(430, 950),
        tl0=(245, 480), tl1=(172, 630), tl2=(115, 765), tr0=(430, 470), tr1=(452, 590), tr2=(470, 700), tb0=(300, 600), tb1=(290, 725), ap0=(360, 430), ap1=(340, 685),
        bk0=(255, 440), bk1=(232, 310), fi_a=(520, 283), fi_b=(507, 342),
    ), parent=HANG,
    layers=layers(
        "idle", ("coat_back", ["hips", *TAIL_B, "tr1-tr2"]), ("leg_far", LEG_R), ("boot_far", ["kn_r-an_r", "an_r-to_r"]), ("leg_near", LEG_L), ("boot_near", ["kn_l-an_l", "an_l-to_l"]),
        ("sleeve_staff", ["sh_r-el_r"]), ("torso", CHEST), ("coat_right", [*CHEST, *TAIL_R]), ("apron", ["hips", "ap0-ap1"]),
        ("head", ["neck-head"]), ("head_blink", ["neck-head"]), ("head_smile", ["neck-head"]), ("forearm_staff", ["el_r-ha_r"]), ("cuff_staff", ["el_r-ha_r"]),
        ("coat_left", [*CHEST, *TAIL_L]), ("sleeve_book", ["sh_l-el_l"]), ("ledgers", ["bk0-bk1"]), ("forearm_book", ["el_l-ha_l"]), ("cuff_book", ["el_l-ha_l"]), ("fingers_staff", ["fi_a-fi_b"])))

CAST = Drawing(
    "cast", "ruslan/tier1_cast.png", foot=(318, 970),
    joints=dict(
        hips=(285, 520), chest=(265, 395), neck=(262, 325), head=(278, 200),
        sh_l=(178, 362), el_l=(100, 470), ha_l=(195, 535), sh_r=(328, 345), el_r=(425, 322), ha_r=(514, 292),
        hip_l=(235, 590), kn_l=(140, 730), an_l=(92, 870), to_l=(85, 935), hip_r=(345, 600), kn_r=(455, 710), an_r=(500, 890), to_r=(570, 950),
        tl0=(200, 575), tl1=(105, 665), tl2=(48, 775), tr0=(365, 505), tr1=(450, 590), tr2=(562, 630), tb0=(290, 620), tb1=(270, 760), ap0=(300, 510), ap1=(285, 718),
        bk0=(190, 540), bk1=(178, 422), fi_a=(530, 268), fi_b=(498, 318),
    ), parent=HANG,
    layers=layers(
        "cast", ("coat_back", ["hips", *TAIL_B, "tr1-tr2", "tl1-tl2"]), ("leg_far", LEG_R), ("boot_far", ["kn_r-an_r", "an_r-to_r"]), ("leg_near", LEG_L), ("boot_near", ["kn_l-an_l", "an_l-to_l"]),
        ("torso", CHEST), ("apron", ["hips", "ap0-ap1"]), ("sleeve_staff", ["sh_r-el_r"]), ("coat_right", [*CHEST, *TAIL_R]), ("head", ["neck-head"]),
        ("forearm_staff", ["el_r-ha_r"]), ("cuff_staff", ["el_r-ha_r"]), ("coat_left", [*CHEST, *TAIL_L]), ("sleeve_book", ["sh_l-el_l"]), ("ledgers", ["bk0-bk1"]),
        ("forearm_book", ["el_l-ha_l"]), ("cuff_book", ["el_l-ha_l"]), ("fingers_staff", ["fi_a-fi_b"])))

HURT = Drawing(
    "hurt", "ruslan/tier1_hurt.png", foot=(280, 970),
    joints=dict(
        hips=(318, 440), chest=(240, 310), neck=(200, 222), head=(185, 100),
        sh_l=(120, 272), el_l=(178, 355), ha_l=(318, 280), sh_r=(338, 285), el_r=(406, 350), ha_r=(478, 462),
        hip_l=(290, 500), kn_l=(255, 660), an_l=(112, 880), to_l=(105, 950), hip_r=(425, 560), kn_r=(465, 660), an_r=(392, 880), to_r=(450, 930),
        tl0=(200, 480), tl1=(100, 570), tl2=(65, 710), tr0=(362, 405), tr1=(400, 455), tr2=(415, 480), tb0=(230, 560), tb1=(180, 665), ap0=(330, 440), ap1=(400, 645),
        bk0=(290, 335), bk1=(268, 232), fi_a=(484, 472), fi_b=(460, 440),
    ), parent=HANG,
    layers=layers(
        "hurt", ("coat_back", ["hips", *TAIL_B, "tl1-tl2"]), ("leg_far", LEG_R), ("boot_far", ["kn_r-an_r", "an_r-to_r"]), ("leg_near", LEG_L), ("boot_near", ["kn_l-an_l", "an_l-to_l"]),
        ("torso", CHEST), ("coat_far", ["hips-chest", "chest-sh_r", "tr0-tr1"]), ("apron", ["hips", "ap0-ap1"]), ("coat_left", [*CHEST, *TAIL_L]), ("head", ["neck-head"]),
        ("sleeve_staff", ["sh_r-el_r"]), ("forearm_staff", ["el_r-ha_r"]), ("cuff_staff", ["el_r-ha_r"]), ("ledgers", ["bk0-bk1"]), ("sleeve_book", ["sh_l-el_l"]),
        ("cuff_book", ["el_l-ha_l"]), ("forearm_book", ["el_l-ha_l"])))

WON = Drawing(
    "victory", "ruslan/tier1_victory.png", foot=(300, 1002), size=1.24,
    joints=dict(
        hips=(338, 558), chest=(325, 425), neck=(298, 355), head=(290, 255),
        sh_l=(205, 395), el_l=(135, 500), ha_l=(235, 565), sh_r=(370, 368), el_r=(434, 312), ha_r=(498, 228),
        hip_l=(270, 610), kn_l=(220, 760), an_l=(185, 920), to_l=(180, 985), hip_r=(360, 610), kn_r=(358, 780), an_r=(375, 910), to_r=(435, 965),
        tl0=(235, 610), tl1=(150, 690), tl2=(105, 790), tr0=(405, 590), tr1=(440, 690), tr2=(478, 785), tb0=(310, 680), tb1=(300, 780), ap0=(340, 550), ap1=(330, 745),
        bk0=(232, 565), bk1=(225, 455), fi_a=(508, 205), fi_b=(497, 250),
    ), parent=HANG,
    layers=layers(
        "victory", ("coat_back", ["hips", *TAIL_B, "tr1-tr2", "tl1-tl2"]), ("leg_far", LEG_R), ("boot_far", ["kn_r-an_r", "an_r-to_r"]), ("leg_near", LEG_L), ("boot_near", ["kn_l-an_l", "an_l-to_l"]),
        ("torso", CHEST), ("apron", ["hips", "ap0-ap1"]), ("sleeve_staff", ["sh_r-el_r"]), ("coat_right", [*CHEST, *TAIL_R]), ("head", ["neck-head"]),
        ("forearm_staff", ["el_r-ha_r"]), ("cuff_staff", ["el_r-ha_r"]), ("coat_left", [*CHEST, "sh_l-el_l", *TAIL_L]), ("ledgers", ["bk0-bk1"]),
        ("forearm_book", ["el_l-ha_l"]), ("cuff_book", ["el_l-ha_l"]), ("fingers_staff", ["fi_a-fi_b"])))

# What is drawn in front of the ledger, and in front of the staff.
OVER_LEDGER = {"idle": ["forearm_book", "cuff_book"], "victory": ["forearm_book", "cuff_book"], "cast": ["forearm_book", "cuff_book"], "hurt": ["sleeve_book", "cuff_book", "forearm_book"]}
OVER_STAFF = {"idle": ["fingers_staff"], "victory": ["fingers_staff"], "cast": ["fingers_staff"], "hurt": ["sleeve_staff", "forearm_staff", "cuff_staff"]}
# Where the crab stands on the upper edge of the ledger, and how that edge slopes.
PERCH = {"idle": ((236, 311), 0.0), "victory": ((222, 468), 0.0), "cast": ((177, 424), 0.0), "hurt": ((284, 236), -19.0)}

CRAB = Drawing("crab", "ruslan/tier1_idle.png", foot=(236, 311),
               joints=dict(lg0=(212, 292), lg1=(262, 292), bd0=(238, 293), bd1=(238, 268), cl0=(217, 293), cl1=(250, 316), cr0=(276, 286), cr1=(261, 307)), parent=dict(cl0="bd0", bd1="bd0", cr0="bd0", cl1="cl0", cr1="cr0"),
               layers=[Layer(f"crab_{n}", picture=f"parts/idle/crab_{n}.png", bones=[b]) for n, b in (("claw_l", "cl0-cl1"), ("claw_r", "cr0-cr1"), ("body", "bd0-bd1"), ("legs", "lg0-lg1"))])
CHEER = Drawing("cheer", "ruslan/tier1_victory.png", foot=(222, 468), size=1.24,
                joints=dict(lg0=(205, 450), lg1=(245, 450), bd0=(222, 448), bd1=(222, 418), cl0=(206, 441), cl1=(188, 405), cr0=(242, 434), cr1=(250, 400)), parent=dict(cl0="bd0", bd1="bd0", cr0="bd0", cl1="cl0", cr1="cr0"),
                layers=[Layer(n, picture=f"parts/victory/{n}.png", bones=[b]) for n, b in (("body", "bd0-bd1"), ("claw_l", "cl0-cl1"), ("claw_r", "cr0-cr1"), ("legs", "lg0-lg1"))])
DRAWINGS = {"idle": IDLE, "cast": CAST, "hurt": HURT, "victory": WON, "crab": CRAB, "cheer": CHEER}


# The staff ----------------------------------------------------------------------------------------------------------------------------------

HUB, TIP, BUTT = (537, 197), (561, 20), (417, 777)
GRIP = 117.0  # dots from the hub down to where he holds it
LONG = math.dist(HUB, BUTT)


def head_name(turned, opened, fire, phase):
    """The picture of the dividers. They look the same after half a turn."""
    return f"t{round(turned) % 180:03d}_o{round(opened)}_f{round(fire * 10):02d}_p{round(phase * 20) % 20:02d}"


class Staff:
    """The staff of one clip. Every state of the dividers is a picture of its own, so a clip only loads those it shows."""

    def __init__(self, clip):
        self.drawing = Drawing(f"staff_{clip}", "ruslan/tier1_idle.png", foot=HUB, joints=dict(hub=HUB, tip=TIP, butt=BUTT), layers=[Layer("shaft", picture="parts/staff/shaft.png", bones=["hub-butt"])])

    def at(self, x, y, lean, grip=GRIP, short=1.0, turned=0.0, opened=23.5, fire=1.0, phase=0.0):
        """Held at (x, y), `lean` degrees clockwise from how it leans when he stands. `short` is how much of it is seen below the hand when it points at us."""
        name = "head_" + head_name(turned, opened, fire, phase)
        if name not in {layer.name for layer in self.drawing.layers}:
            self.drawing.layers.insert(0, Layer(name, picture=f"parts/staff/{name}.png", bones=["hub-tip"], spare=True))
        p = self.drawing.pose()
        p.show("shaft", name)
        c, s, unit = math.cos(math.radians(lean)), math.sin(math.radians(lean)), self.drawing.unit
        turn = lambda dx, dy: (x + (dx * c - dy * s) * unit, y + (dx * s + dy * c) * unit)  # noqa: E731
        down = [(b - a) / LONG for a, b in zip(HUB, BUTT)]
        p.at["hub"] = turn(-down[0] * grip, -down[1] * grip)
        p.at["tip"] = turn(-down[0] * grip + TIP[0] - HUB[0], -down[1] * grip + TIP[1] - HUB[1])
        p.at["butt"] = turn(down[0] * (LONG - grip) * short, down[1] * (LONG - grip) * short)
        return p


# How the fist holds the staff in each painting: degrees from how it leans in the picture of him standing.
HELD = {"idle": 0.0, "cast": 21.0, "hurt": 135.0, "victory": 3.0}


def shown(pose, names):
    out = pose.copy()
    out.only = set(names)
    return out


def figure(pose, staff, crab=None, under=False):
    """The man with his staff in his hand and the crab on his ledger, or behind it. `staff` is what Staff.at takes after the place."""
    d = pose.drawing.name
    pose = pose.copy()
    held, lean, more = staff
    for j in ("fi_a", "fi_b"):
        pose.turn(j, lean - HELD[d], about="ha_r")
    names = [layer.name for layer in pose.drawing.layers]
    book, hand = OVER_LEDGER[d], OVER_STAFF[d]
    rest = shown(pose, [n for n in names if n not in book + hand + ["ledgers"]])
    pole = held.at(*pose.at["ha_r"], lean, **more)
    fist = shown(pose, hand)
    out = [rest, pole, fist] if d == "hurt" else [rest]
    crab = [crab] if crab else []
    out += [*crab, shown(pose, ["ledgers"])] if under else [shown(pose, ["ledgers"]), *crab]
    out.append(shown(pose, book))
    return Frame(*out, *([] if d == "hurt" else [pole, fist]))


def put(pose, x, y, lean):
    """Moves a whole small puppet from (0, 0) to a place and turns it."""
    c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    for j, (px, py) in pose.at.items():
        pose.at[j] = (x + px * c - py * s, y + px * s + py * c)
    return pose


def perch(pose, crab, along=0.0, up=0.0):
    """Sets a crab on the ledger of a pose: `along` its upper edge and `up` from it, in world units."""
    d = pose.drawing
    (px, py), slope = PERCH[d.name]
    a, b, ra, rb = pose.at["bk0"], pose.at["bk1"], pose.rest("bk0"), pose.rest("bk1")
    lean = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]) - math.atan2(rb[1] - ra[1], rb[0] - ra[0]))
    wx, wy = d.world((px, py))
    c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    ox, oy = wx - rb[0], wy - rb[1]
    t = math.radians(slope + lean)
    return put(crab, b[0] + ox * c - oy * s + along * math.cos(t) + up * math.sin(t), b[1] + ox * s + oy * c + along * math.sin(t) - up * math.cos(t), slope + lean)


def crab(bob=0.0, tilt=0.0, big=0.0, small=0.0):
    """The crab: its body up by `bob`, tilted, and its claws lifted by so many degrees."""
    p = CRAB.pose()
    p.shift("bd0", 0.0, -bob).turn("bd1", tilt, about="bd0")
    p.turn("cl1", -big, about="cl0").turn("cr1", big * 0.0 + small, about="cr0")
    return p


def cheer(bob=0.0, tilt=0.0, big=0.0, small=0.0):
    p = CHEER.pose()
    p.shift("bd0", 0.0, -bob)
    for j in ("bd1", "cl0", "cr0"):
        p.turn(j, tilt, about="bd0")
    p.turn("cl1", big, about="cl0").turn("cr1", small, about="cr0")
    return p


CLOTH = [["tl0", "tl1", "tl2"], ["tr0", "tr1", "tr2"], ["tb0", "tb1"], ["ap1"]]


# Standing -----------------------------------------------------------------------------------------------------------------------------------

def standing(t):
    """He hardly moves: one breath, and a look at his instrument."""
    p = IDLE.pose()
    breath = (1 - math.cos(2 * math.pi * t)) / 2
    late = (1 - math.cos(2 * math.pi * (t - 0.06))) / 2
    p.shift("chest", 0.0, -1.2 * breath)
    for s in ("sh_l", "sh_r"):
        p.shift(s, 0.0, -0.5 * late)
    x, y = IDLE.world(IDLE.joints["ha_r"])
    p.reach("ha_r", x, y - 0.6 * late, follow=0.0)
    p.turn("head", track(t * 20, (4.5, 0), (8, -3.6), (12, -3.6), (15.5, 0.8), (18.5, 0)))
    for k, j in enumerate(("tl1", "tl2", "tr1", "tr2", "tb1")):
        p.shift(j, 0.7 * wave(t, 1, 0.1 + 0.05 * k) * (1 + k % 2), 0.0, alone=True)
    return p


# What the crab does while he stands there, frame by frame: along the ledger, body up, tilt, big claw, small claw.
FIDGET = [(0, 0, 0, 0, 0), (0, 0, 0, 0, 0), (0, 1.0, -4, 10, 0), (0, 2.0, -7, 42, 0), (0, 0.4, 3, -6, 0), (0, 2.0, -7, 42, 0), (0, 0.4, 3, -6, 0), (0, 0, 0, 0, 0), (0, 0.6, 0, 0, 14), (2.5, 1.4, 6, 8, 0),
          (5, 0.2, 2, 0, 12), (7, 1.2, 6, 6, 0), (7.5, 0.4, 0, 0, 26), (7.5, 1.0, -3, 0, 4), (7.5, 0.4, 0, 0, 26), (7.5, 0, 0, 0, 0), (5, 1.3, -6, 8, 0), (2.5, 0.2, -2, 0, 10), (0, 1.0, -5, 5, 0), (0, 0, 0, 0, 0)]


def rest_staff(held, i=0):
    return held, 0.0, dict(turned=9 * i, phase=i / 20, fire=[1.0, 1.0, 1.1, 1.0, 0.9][i % 5])


def idle():
    held, out = Staff("idle"), []
    for i in range(20):
        p = standing(i / 20)
        if i in (4, 14):
            p.swap("head", "head_blink")
        along, bob, tilt, big, small = FIDGET[i]
        out.append(figure(p, rest_staff(held, i), perch(p, crab(bob, tilt, big, small), along)))
    return out


# In the fight -------------------------------------------------------------------------------------------------------------------------------

GUARD_LEAN = -9.0
FLAME = (246, 164, 82)


def measuring(i=0.0):
    """Frame i of the fight. He holds the staff upright at arm's length and opens the dividers to the size of the foe, tips it over, and strikes once."""
    p = CAST.pose()
    p.shift("hips", track(i, (0, 0), (2.4, -8), (4, 9, gather), (6, 7), (10, 6), (15, 0)), track(i, (0, 0), (2.4, 3), (4, 5, gather), (10, 4), (15, 0)))
    p.turn("chest", track(i, (0, 0), (2.4, -5), (4, 8, gather), (6, 6), (10, 5), (15, 0)))
    p.turn("head", track(i, (0, -2), (2.4, 4), (4, -6, gather), (10, -4), (15, -2)))
    x, y = track(i, (0, 60), (2.4, 46), (4, 72, gather), (5.5, 67), (10, 66), (15, 60)), track(i, (0, -187), (2.4, -193), (4, -197, gather), (6, -195), (10, -195), (15, -187))
    p.reach("ha_r", x, y, follow=0.0)
    return p


def measured_staff(held, i=0.0):
    lean = track(i, (0, GUARD_LEAN), (2.4, GUARD_LEAN - 13), (4, 64, gather), (5.2, 57), (10, 58), (14.5, GUARD_LEAN))
    return held, lean, dict(short=track(i, (0, 0.92), (2.4, 0.92), (4, 0.62), (10, 0.62), (14.5, 0.92)), grip=track(i, (2.4, GRIP), (4, 66, gather), (10, 66), (13.5, GRIP)), opened=round(track(i, (0, 36), (1, 30), (2, 26), (3, 18), (11, 18), (13, 30), (15, 36))),
                            fire=round(track(i, (0, 1.0), (2.4, 1.2), (4, 1.4), (7, 1.0), (11, 0.8), (15, 1.0)), 1), phase=i / 16)


def fighting_crab(p, i=0.0):
    """It ducks when he strikes and holds on."""
    low = track(i, (0, 0), (2.4, -1.0), (4, -3.0), (10, -1.5), (13, 0))
    return perch(p, crab(low, track(i, (0, 0), (4, -8), (12, 0)), track(i, (0, 0), (2.4, 10), (4, -8), (12, 0)), 0))


def sweep(i):
    """The dividers come down too fast to be seen."""
    if i == 4:
        return [Smear(arc(58, -194, 64, -104, -24, 13), color=FLAME, strong=0.6)]
    if i == 5:
        return [Smear(arc(60, -194, 64, -62, -26, 6), color=FLAME, strong=0.3)]
    return []


def strike():
    """The poses of the fight with the coat in its swing. The clips before and after it take their first or last pose from here, or the coat jumps."""
    return trail([measuring(i) for i in range(16)], CLOTH, stiff=130, damp=12, loop=True)


def combat():
    held, out = Staff("combat"), []
    for i, p in enumerate(strike()):
        f = figure(p, measured_staff(held, i), fighting_crab(p, i))
        out.append(Frame(*sweep(i), *f.things))
    return out


def mix(a, b, u):
    return a + (b - a) * u


def staffs(a, b, u, **more):
    """The staff on its way from how `a` holds it to how `b` does."""
    keys = dict(short=1.0, opened=23.5, fire=1.0, turned=0.0, phase=0.0, grip=GRIP)
    x, y = {**keys, **a[2]}, {**keys, **b[2]}
    mid = {k: mix(x[k], y[k], u) for k in keys}
    mid["fire"], mid["opened"] = round(mid["fire"], 1), round(mid["opened"])
    return a[0], mix(a[1], b[1], u), {**mid, **more}


def combat_enter():
    held, out, poses = Staff("combat_enter"), [], []
    a, b = standing(0), strike()[0]
    for i in range(12):
        u = track(i, (0, 0), (2, -0.05), (7.5, 1.05), (11, 1))
        p = between(a, b, u) if i < 5 else between(b, a, 1 - u)
        dip = track(i, (0, 0), (2, 5), (5, -3), (8, 4), (11, 0))
        p.shift("hips", track(i, (0, 0), (2, -4), (5, 0), (11, 0)), dip)
        # The front foot steps.
        lift = track(i, (1.5, 0), (4.5, -11), (7.5, 0))
        p.shift("an_r", 0, lift).turn("to_r", lift * 1.6)
        poses.append(p)
    trail(poses[1:-1], CLOTH, stiff=150, damp=13, seconds=0.03)
    poses[0], poses[-1] = a, b
    for i, p in enumerate(poses):
        u = track(i, (0, 0), (2, -0.12), (7, 1.15), (11, 1))
        s = staffs(rest_staff(held), measured_staff(held), u, opened=round(track(i, (6, 23.5), (10, 38), (11, 36))), phase=i / 20 if i < 11 else 0.0)
        s = (s[0], s[1] + track(i, (0, 0), (4, 24), (8, -4), (11, 0)), s[2])
        out.append(figure(p, s, perch(p, crab(track(i, (0, 0), (2, 1), (5, -2), (9, 1), (11, 0)), 0, track(i, (0, 0), (5, 14), (11, 0))))))
    return out


# Hit ----------------------------------------------------------------------------------------------------------------------------------------

def reeling(i):
    """After the blow: pushed back over his heels, then holding the ledger up as a shield."""
    p = HURT.pose()
    p.shift("hips", track(i, (2, -13), (3.5, -9), (5, -7), (9, 0), (10, 0)), track(i, (2, -3), (4, 7), (6, 2), (9, 0)))
    p.turn("chest", track(i, (2, -11), (5, -6), (9, 0), (12, 2)))
    p.turn("head", track(i, (2, -9), (3.5, 6), (5.5, -3), (9, 0), (12, 6)))
    x, y = HURT.world(HURT.joints["ha_r"])
    p.reach("ha_r", x + track(i, (2, -14), (5, -5), (9, 0)), y + track(i, (2, -24), (4, 4), (6, 0), (9, 0)), follow=0.0)
    return p


def failure():
    held, out, poses = Staff("failure"), [], []
    a, b, c = strike()[0], reeling(2), standing(0)
    for i in range(20):
        if i == 0:
            p = a
        elif i == 1:
            p = between(a, b, 0.45)
        elif i < 13:
            p = reeling(i)
        else:
            u = track(i, (12, 0), (14, 0.5), (16.5, 1.04), (18, 1))
            p = between(reeling(12), c, u) if i < 14 else between(c, reeling(12), 1 - u)
            if i > 13:
                # The staff comes up close to the body.
                p.reach("ha_r", track(i, (14, 46), (17, c.at["ha_r"][0])), track(i, (14, -172), (16.5, c.at["ha_r"][1] - 2), (18, c.at["ha_r"][1])), follow=0.0)
        poses.append(p)
    trail(poses[1:-1], CLOTH, stiff=60, damp=9, seconds=0.09, share=0.8)
    poses[0], poses[-1] = a, c
    fire = [1.0, 0.7, 0.9, 0.4, 0.7, 0.3, 0.5, 0.2, 0.3, 0.1, 0.1, 0.2, 0.1, 0.1, 0.2, 0.3, 0.6, 1.1, 1.0, 1.0]
    for i, p in enumerate(poses):
        lean = track(i, (0, GUARD_LEAN), (1, 34), (2, 92), (3.4, 141), (5, 133), (9, 135), (12, 137), (16, -7), (18, 0))
        s = (held, lean, dict(short=track(i, (0, 0.92), (2, 0.15), (13, 0.15), (14, 0.7), (16, 1.0)), grip=track(i, (12, GRIP), (14, 80), (16.5, GRIP)), opened=round(track(i, (0, 36), (3, 14), (5, 28), (7, 20), (9, 23.5))), fire=fire[i], phase=i / 20 if i < 19 else 0.0))
        # It jumps with fright and goes behind the ledger, looks over the edge, and comes back when all is quiet.
        up = track(i, (0, 0), (2, 9), (3, 6), (5, -11, gather), (7, -13), (9, -4.0), (11, -4.0), (12, -9), (14, -12), (16, -7), (17, 2), (18, 0))
        k = crab(0, track(i, (0, 0), (2, -14), (4, 10), (9, 0)), track(i, (0, 0), (2, 70), (4, 30), (6, 0)), track(i, (0, 0), (2, 60), (5, 0)))
        out.append(figure(p, s, perch(p, k, track(i, (0, 0), (2, 0), (5, -2), (9, -3), (12, -3), (16, 0)), up), under=4 <= i <= 16))
    return out


# Won ----------------------------------------------------------------------------------------------------------------------------------------

# What is higher than 357 above the ground is not seen, so he holds the staff close under the dividers and a little to the side.
HIGH, HIGH_LEAN, HIGH_GRIP = (86.0, -276.0), 11.0, 62.0


def raised(i):
    """The staff goes up, he laughs, and once more he thrusts it up as high as he can."""
    p = WON.pose()
    up = track(i, (3, 26), (5, -5, quick), (6.5, 0), (8, 9), (9.4, -7, quick), (11, 0), (13, 1), (16, 58))
    p.shift("hips", 0.0, track(i, (3, 9), (5, -3, quick), (6.5, 0), (8, 5), (9.4, -4, quick), (11, 0), (13, 0), (16, 3)))
    p.turn("chest", track(i, (3, 5), (5, -2.5, quick), (6.5, 0), (8, 2.5), (9.4, -3, quick), (11.5, 0), (16, 0)))
    p.turn("head", track(i, (3, 6), (5.5, -5), (8, 3), (10, -7), (12.5, -2), (16, 3)))
    p.reach("ha_r", HIGH[0] + track(i, (3, -10), (5, 0), (13, 0), (16, -8)), HIGH[1] + up, follow=0.0)
    return p


def gathering(i):
    """Out of the fight: he draws the staff in and goes down a little before he stands up with it."""
    p = CAST.pose()
    p.shift("hips", track(i, (0, 0), (2, -3), (3, 1)), track(i, (0, 0), (2, 8), (3, 2, gather)))
    p.turn("chest", track(i, (0, 0), (2, 6), (3, -2, gather)))
    p.turn("head", track(i, (0, -2), (2, 7), (3, 0)))
    p.reach("ha_r", track(i, (0, 60), (2, 46), (3, 62, gather)), track(i, (0, -187), (2, -158), (3, -205, gather)), follow=0.0)
    return p


def lowered(i):
    """The staff comes back to where he holds it when he stands; the smile stays a moment longer."""
    p = standing(0)
    x, y = IDLE.world(IDLE.joints["ha_r"])
    p.reach("ha_r", x + track(i, (15, 8), (18.5, 0)), y + track(i, (15, -24), (17.5, 2), (18.6, 0)), follow=0.0)
    return p.swap("head", "head_smile") if i < 18 else p


def celebrate():
    held, out, poses = Staff("celebrate"), [], []
    a = strike()[15]
    for i in range(20):
        if i < 3:
            poses.append(a if i == 0 else gathering(i))
        elif i < 5:
            # The stance of the fight becomes the one of joy while the staff goes up too fast to be followed.
            poses.append(between(raised(i), gathering(3), [0.55, 0.12][i - 3]))
        elif i < 16:
            poses.append(raised(i) if i < 14 else between(raised(i), lowered(16), [0.1, 0.45][i - 14]))
        else:
            poses.append(between(lowered(i), raised(16), [0.3, 0.06][i - 16]) if i < 18 else lowered(i))
    trail(poses[1:-1], CLOTH, stiff=60, damp=9, seconds=0.09, share=0.8)
    poses[0], poses[-1] = a, standing(0)
    for i, p in enumerate(poses):
        lean = track(i, (0, GUARD_LEAN), (2, -16), (4, HIGH_LEAN + 5, quick), (6, HIGH_LEAN), (8, HIGH_LEAN - 5), (9.4, HIGH_LEAN + 4), (11, HIGH_LEAN), (13, HIGH_LEAN), (18, 0))
        s = (held, lean, dict(grip=track(i, (1, GRIP), (4, HIGH_GRIP), (13, HIGH_GRIP), (17.5, GRIP)), short=track(i, (0, 0.92), (3, 1.0)),
                              opened=round(track(i, (0, 36), (3, 23.5), (9, 23.5), (10, 30), (13, 23.5))),
                              fire=round(track(i, (0, 1.0), (3, 1.0), (5, 1.5), (7, 1.1), (8, 1.0), (9.4, 1.7), (13, 1.2), (17, 1.0)), 1), phase=(i - 1) / 20 % 1 if i < 19 else 0.0))
        if 4 <= i <= 15:
            hop = [4, 9, 3, 0, 0, 11, 9, 2, 0, 7, 5, 0][i - 4]
            sway = [0, -8, -12, 4, 10, 0, -10, -12, 6, 10, -4, 0][i - 4]
            k = perch(p, cheer(0.6 if hop else -1.0, sway, sway * 1.2 + 6, sway * 1.2 - 6), 0, hop * 0.45)
        else:
            k = perch(p, crab(track(i, (0, 0), (2, -2.5), (3, 1.5), (16, 1.5), (18, 0)), 0, track(i, (1, 0), (3, 40), (16, 20), (18, 0))))
        out.append(figure(p, s, k))
    return out


CLIPS = {"idle": idle, "combat_enter": combat_enter, "combat": combat, "failure": failure, "celebrate": celebrate}
SINGLES = {name: {"ink": {"vivid": 1.0}, "detail": [vest, GLASSES[name]]} for name, vest in {
    "tier1_idle": [(330, 250), (396, 262), (424, 420), (318, 420), (333, 330)],
    "tier1_cast": [(238, 330), (300, 330), (325, 400), (337, 480), (300, 500), (215, 480), (235, 400)],
    "tier1_victory": [(295, 370), (360, 385), (396, 520), (385, 540), (310, 540)],
    "tier1_hurt": [(246, 380), (290, 345), (340, 350), (358, 420), (320, 442), (250, 442)],
    "tier2_idle": [(316, 235), (372, 235), (422, 400), (370, 412), (318, 372)],
    "tier3_idle": [(312, 235), (372, 235), (430, 400), (370, 412), (314, 372)],
    "tier4_idle": [(308, 235), (372, 235), (434, 400), (370, 412), (310, 372)],
}.items()}
# Without the pale cloud around the dividers, which is left over from the background of the painting.
SINGLES["tier1_cast"]["picture"] = "parts/single/tier1_cast.png"
