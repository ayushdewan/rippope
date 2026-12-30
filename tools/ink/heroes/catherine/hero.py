"""Catherine, "Ca++erine": a burning book in one hand, saw-toothed gears of fire from the other. The book feeds the gears and she slings them low
from the hip. Her parts come from cut.py and props.py. See ../HOWTO.md."""
import copy
import math

from puppet import *

PREFIX, SOURCE = "", ""


def part(name, *bones, **more):
    return Layer(name, picture=f"parts/{name}.png", bones=list(bones), **more)


def disc(x, y, rx, ry, n=20):
    return [(x + rx * math.cos(2 * math.pi * i / n), y + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


# Small marks to keep as painted: the ++ on her cap, on the book and on the gears.
CAP, EMBLEM, HUB = [disc(332, 131, 22, 17)], [disc(567, 348, 17, 17)], [disc(344, 512, 38, 25)]
HEAD = ["neck-head"]
SH, EL, HA = (280, 272), (250, 395), (165, 418)


def mirror(p, a, b):
    """The place on the other side of the line from a to b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    k = 2 * ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)
    return (a[0] * 2 + k * dx - p[0], a[1] * 2 + k * dy - p[1])


BODY1 = Drawing(
    "cath", "tier1_idle.png", foot=(307, 1006),
    joints=dict(
        hips=(345, 445), chest=(345, 300), neck=(335, 235), head=(338, 70), hair0=(290, 165), hair1=(262, 215),
        sh_l=(280, 272), el_l=(250, 395), cu_l=(222, 398), ha_l=(165, 418), fi_l=(115, 372), cu_f=mirror((222, 398), SH, EL), fi_f=mirror((115, 372), EL, HA),
        sh_r=(396, 286), el_r=(421, 416), cu_r=(449, 418), ha_r=(490, 430), fi_r=(520, 385), bk0=(500, 415), bk1=(525, 312),
        hip_l=(300, 520), kn_l=(248, 690), an_l=(180, 850), to_l=(195, 990), hip_r=(388, 520), kn_r=(403, 692), an_r=(393, 825), to_r=(440, 940),
        sk0=(350, 470), sk1=(348, 570), sk2=(342, 668), sl2=(250, 655), sr2=(450, 648), ho0=(312, 440), ho1=(268, 558),
        fl0=(275, 495), fl1=(195, 645), fr0=(436, 500), fr1=(458, 655),
        cl0=(290, 300), cl1=(420, 400), ta0=(285, 240), ta1=(225, 255), ta2=(158, 278), tb0=(280, 256), tb1=(215, 320), tb2=(140, 365),
    ),
    parent=dict(hair0="head", hair1="hair0", cu_l="ha_l", fi_l="ha_l", cu_f="ha_l", fi_f="ha_l", cu_r="ha_r", fi_r="ha_r", bk0="ha_r", bk1="bk0",
                sk0="hips", sk1="sk0", sk2="sk1", sl2="sk1", sr2="sk1", ho0="hips", ho1="ho0", fl0="hips", fl1="fl0", fr0="hips", fr1="fr0",
                cl0="chest", cl1="cl0", ta0="neck", ta1="ta0", ta2="ta1", tb0="neck", tb1="tb0", tb2="tb1"),
    layers=[
        part("clutch", "cl0-cl1", spare=True, detail=[disc(422, 374, 17, 17)]),
        part("hand_r", "el_r-ha_r", "ha_r-fi_r"), part("book", "bk0-bk1", detail=EMBLEM),
        part("cuff_r", "sh_r-el_r", "el_r-cu_r"), part("arm_r", "el_r-ha_r", "ha_r-fi_r"),
        part("sleeve_l", "sh_l-el_l", "el_l-cu_l"), part("fore_l", "el_l-ha_l", "ha_l-fi_l"),
        part("sleeve_f", "sh_l-el_l", "el_l-cu_f", spare=True), part("fore_f", "el_l-ha_l", "ha_l-fi_f", spare=True),
        part("head_grit", *HEAD, spare=True, detail=CAP), part("head_cross", *HEAD, spare=True, detail=CAP), part("head_wince", *HEAD, spare=True, detail=CAP),
        part("collar", "chest-neck", "neck"), part("torso", "hips-chest", "chest-neck", "chest-sh_l", "chest-sh_r"),
        part("holster", "ho0-ho1"), part("skirt", "hips-sk0", "sk0-sk1", "sk1-sk2", "sk1-sl2", "sk1-sr2"),
        part("head", *HEAD, detail=CAP), part("head_blink", *HEAD, spare=True, detail=CAP), part("head_laugh", *HEAD, spare=True, detail=CAP), part("hair", "neck-head", "hair0-hair1"),
        part("neck", "neck", "neck-head"), part("tail1", "ta0-ta1", "ta1-ta2"), part("tail2", "tb0-tb1", "tb1-tb2"),
        part("flap_r", "fr0-fr1"), part("flap_l", "fl0-fl1"),
        part("boot_r", "an_r-to_r"), part("boot_l", "an_l-to_l"), part("leg_r", "hip_r-kn_r", "kn_r-an_r"), part("leg_l", "hip_l-kn_l", "kn_l-an_l"),
        part("sleeve_r", "sh_r-el_r", "el_r-cu_r"),
    ])

PROP_NAMES = [f"{n}{i}" for n, k in (("gear", 3), ("star", 3), ("spin", 3), ("fire", 4), ("whirl", 4), ("puff", 3), ("page", 6)) for i in range(k)] + ["gear_blur", "gear_dead"]
PROPS = Drawing("prop", "tier1_idle.png", foot=(344, 512), joints=dict(c=(344, 512), u=(344, 412)), parent=dict(u="c"),
                layers=[part(n, "c-u", spare=True, detail=HUB if n[:4] in ("gear", "star", "spin") else []) for n in PROP_NAMES])


def prop(name, at, size=1.0, turn=0.0, solid=1.0):
    """One of the props with its middle at a place, `size` 1 being as large as painted: a gear is then 61 units wide."""
    d = copy.copy(PROPS)
    d.unit = UNIT * size
    p = d.pose()
    a = math.radians(turn)
    p.at = {"c": tuple(at), "u": (at[0] + math.sin(a) * 100 * d.unit, at[1] - math.cos(a) * 100 * d.unit)}
    p.hidden.discard(name)
    return p.fade(name, solid)


def book_turn(p):
    a, b = p.at["bk0"], p.at["bk1"]
    c, d = p.rest("bk0"), p.rest("bk1")
    return math.degrees(math.atan2(b[0] - a[0], a[1] - b[1]) - math.atan2(d[0] - c[0], c[1] - d[1]))


def on_book(p, dx, dy):
    """A place that goes with the book, given from the top of its spine."""
    a = math.radians(book_turn(p))
    x, y = p.at["bk1"]
    return (x + dx * math.cos(a) - dy * math.sin(a), y + dx * math.sin(a) + dy * math.cos(a))


BOOK = ("book", "hand_r")


def scene(p, i, fire=1.0, page=None, back=(), front=(), mid=()):
    """A frame: things behind her, she herself, the fire in the book, the book, a leaf that turns, things in front."""
    rest, book = p.copy().hide(*BOOK), p.copy()
    book.show(*[name for name in BOOK if name not in p.hidden])
    out = [*back, rest, *mid]
    if fire > 0.05:
        out.append(prop(f"fire{i % 4}", on_book(p, 1, 4), 0.55 + 0.45 * fire, book_turn(p)))
    out.append(book)
    if page is not None:
        out.append(prop(f"page{min(int(page * 6), 5)}", on_book(p, -1, 2), 1.0, book_turn(p)))
    return Frame(*out, *front)


def stand(t=0.0):
    """How she stands at rest, `t` once round the idle clip."""
    p = BODY1.pose()
    p.shift("hips", 2.8 * wave(t), 0.6 - 0.6 * wave(t, 1, 0.12))
    p.turn("chest", 0.8 * wave(t, 1, 0.5)).shift("chest", 0, -1.2 * wave(t, 1, 0.35))
    p.turn("head", 1.2 * wave(t, 1, 0.30) + track(t * 20, (5, 0), (8, 3), (12, 3), (15, 0)))
    p.turn("el_l", 3.0 * wave(t, 1, 0.1)).turn("ha_l", 5.0 * wave(t, 1, 0.2))
    x, y = p.at["ha_r"]
    p.reach("ha_r", x + 0.8 * wave(t, 1, 0.3), y + 1.6 * wave(t, 1, 0.45), follow=0.6)
    return p


CLOTH = [["ta1", "ta2"], ["tb1", "tb2"], ["hair1"], ["sk1", "sk2"], ["sl2"], ["sr2"], ["ho1"], ["fl1"], ["fr1"]]


def wind(p, t, much=1.0):
    """The scarf ends in the warm draught of the book."""
    for a, late in (("ta", 0.0), ("tb", 0.23)):
        p.turn(a + "1", 5 * much * wave(t, 1, late)).turn(a + "2", 10 * much * wave(t, 1, late + 0.18))
    return p.turn("hair1", 4 * much * wave(t, 1, 0.4))


def idle_poses():
    n = 20
    poses = [wind(stand(i / n), i / n) for i in range(n)]
    return trail(poses, CLOTH, stiff=40, damp=9, seconds=0.2, loop=True, share=0.8)


def hover(p, t):
    """Where the gear over her hand floats, and how large it is."""
    x, y = p.at["ha_l"]
    return (x - 14, y - 38 + 2.5 * wave(t, 2, 0.35)), 0.62


def circle(t):
    """The small gear that goes round her: its place, its size, and whether it is on the near side."""
    a = 2 * math.pi * (t + 0.1)
    return (92 * math.cos(a), -165 + 20 * math.sin(a) - 11 * math.cos(a)), 0.40 * (1 + 0.14 * math.sin(a)), math.sin(a) > 0


def idle_frame(p, i, palm=1.0, small=1.0, fire=1.0):
    t = i / 20
    at, size = hover(p, t)
    over_hand = [prop(f"whirl{i % 4}", at, size * palm), prop(f"gear{i % 3}", at, size * palm)] if palm > 0.05 else []
    at, size, near = circle(t)
    ring = [prop(f"star{i % 3}", at, size * small)] if small > 0.05 else []
    leaf = (i - 6.5) / 6 if 7 <= i <= 12 else None
    return scene(p, i, fire if leaf is None else 0.75, leaf, back=[] if near else ring, front=over_hand + (ring if near else []))


def idle():
    poses = idle_poses()
    poses[13].swap("head", "head_blink")
    return [idle_frame(p, i) for i, p in enumerate(poses)]


def way(a, b):
    return math.atan2(b[1] - a[1], b[0] - a[0])


def arm(p, x, y, front=False, twist=0.0):
    """Puts the throwing hand at a place. `front` takes the arm that is turned over, for reaching toward the foe; `twist` turns the hand at the
    wrist. The elbow hangs down."""
    sh, el, ha, fi, cu = (BODY1.world(q) for q in (SH, EL, HA, BODY1.joints["fi_f" if front else "fi_l"], BODY1.joints["cu_f" if front else "cu_l"]))
    a, b = math.dist(sh, el), math.dist(el, ha)
    top, out = p.at["sh_l"], 1 if front else -1
    d = math.dist(top, (x, y))
    if d > (a + b) * 0.995:
        k = (a + b) * 0.995 / d
        x, y, d = top[0] + (x - top[0]) * k, top[1] + (y - top[1]) * k, (a + b) * 0.995
    d = max(d, abs(a - b) + 0.5)
    along = (a * a - b * b + d * d) / (2 * d)
    high = math.sqrt(max(a * a - along * along, 0)) * out
    ux, uy = (x - top[0]) / d, (y - top[1]) / d
    elbow = (top[0] + ux * along - uy * high, top[1] + uy * along + ux * high)
    now, rest = way(elbow, (x, y)), way(el, ha)

    def put(base, now, rest, at, about):
        c, s = math.cos(now - rest), math.sin(now - rest)
        dx, dy = at[0] - about[0], at[1] - about[1]
        return (base[0] + dx * c - dy * s, base[1] + dx * s + dy * c)

    p.at["el_l"], p.at["ha_l"] = elbow, (x, y)
    p.at["fi_f" if front else "fi_l"] = put((x, y), now + math.radians(twist), rest, fi, ha)
    if front:
        rest = way(el, mirror(ha, sh, el))
    p.at["cu_f" if front else "cu_l"] = put(elbow, now, rest, cu, el)
    if front:
        p.swap("sleeve_l", "sleeve_f").swap("fore_l", "fore_f")
    return p


def beyond(p, far, front=False):
    """A place past the wrist, toward the finger tips."""
    a, b = p.at["ha_l"], p.at["fi_f" if front else "fi_l"]
    k = far / math.dist(a, b)
    return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)


def book_to(p, x, y, turn=0.0):
    """Puts the hand with the book at a place, the book turned from upright."""
    p.reach("ha_r", x, y, follow=0.0)
    e, a = p.at["el_r"], math.radians(turn)
    for j, about, by in (("fi_r", "ha_r", a), ("bk0", "ha_r", a), ("bk1", "ha_r", a), ("cu_r", "el_r", way(e, p.at["ha_r"]) - way(p.rest("el_r"), p.rest("ha_r")))):
        dx, dy = p.rest(j)[0] - p.rest(about)[0], p.rest(j)[1] - p.rest(about)[1]
        p.at[j] = (p.at[about][0] + dx * math.cos(by) - dy * math.sin(by), p.at[about][1] + dx * math.sin(by) + dy * math.cos(by))
    # Held high, the cuff is behind her head.
    return p.hide("cuff_r") if y < -226 else p


def pin(poses, first=None, last=None, over=4):
    """Makes the cloth of a clip begin or end as it hangs in another pose."""
    for chain in CLOTH:
        for j in chain:
            for pose, end, near in ((first, poses[0], lambda i: i), (last, poses[-1], lambda i: len(poses) - 1 - i)):
                if pose is None:
                    continue
                root = BODY1.parent[j]
                while root in [k for c in CLOTH for k in c]:
                    root = BODY1.parent[root]
                off = [(pose.at[j][a] - pose.at[root][a]) - (end.at[j][a] - end.at[root][a]) for a in (0, 1)]
                for i, p in enumerate(poses):
                    w = soft(1 - near(i) / over)
                    if w > 0:
                        p.at[j] = (p.at[j][0] + off[0] * w, p.at[j][1] + off[1] * w)
    return poses


# The strike: a low sling from the hip. ----------------------------------------------------------------------------------------------------------

STEP, BACK = 24.0, -10.0  # how far the feet stand apart in the fight, from where they are at rest


def fight(i):
    """Frame i of the combat clip, any number from 0 to 16; 0 and 16 are the same: wound up, a gear burning at her back hip."""
    k = lambda *keys: track(i, *keys)  # noqa: E731
    p = BODY1.pose()
    p.shift("an_r", STEP).shift("an_l", BACK)
    hx = k((0, -8), (1.2, -15), (3, 18, gather), (4.6, 26, quick), (6.5, 24), (9, 10), (11, 4), (14, -10), (16, -8))
    hy = k((0, 22), (1.2, 29), (3, 21), (4.6, 24), (6.5, 22), (9, 9), (11, 10), (14, 24), (16, 22))
    lean = k((0, 4), (1.2, 0), (3, 13, gather), (4.6, 19, quick), (6.5, 15), (9, 3), (11, 2), (14, 3), (16, 4))
    p.shift("hips", hx, hy).turn("chest", lean)
    p.turn("head", k((0, 3), (1.2, 7), (3, -8), (4.6, -13), (6.5, -10), (9, 8), (11, 6), (14, 3), (16, 3)))
    # The far shoulder goes back as the near one comes, and the other way round.
    twist = k((0, -6), (1.2, -10), (3, 8), (4.6, 13), (6.5, 11), (9, 5), (11, 0), (14, -7), (16, -6))
    p.shift("sh_l", twist, -0.15 * twist).shift("sh_r", -0.4 * twist)
    bx = k((0, 72), (1.2, 74), (3, 80), (4.6, 76), (6.5, 76), (9, 64), (11, 66), (14, 72), (16, 72))
    by = k((0, -190), (1.2, -186), (3, -238, quick), (4.6, -272, quick), (6.5, -268), (9, -184), (11, -184), (14, -192), (16, -190))
    book_to(p, bx + hx * 0.55, by + hy * 0.5, k((0, -4), (1.2, 2), (3, -8), (4.6, 10), (6.5, 7), (9, 5), (11, -4), (14, -4), (16, -4)))
    return p


def fight_arm(p, i):
    k = lambda *keys: track(i, *keys)  # noqa: E731
    x = k((0, -62), (1.2, -68), (2, -46), (3, 30), (4, 88), (5, 92), (6.5, 88), (8, 76), (9.2, 64), (10.4, 42), (11.6, -8), (13, -58), (14.4, -66), (16, -62))
    y = k((0, -132), (1.2, -140), (2, -112), (3, -108), (4, -146), (5, -178), (6.5, -172), (8, -184), (9.2, -196), (10.4, -186), (11.6, -142), (13, -124), (14.4, -136), (16, -132))
    front = 2.5 <= i < 11.2
    tw = k((0, -22), (1.2, -30), (2, 10), (3, 0), (4, 25), (5, 10), (6.5, 0), (8, 25), (9.2, 30), (10.4, 0), (11.6, 0), (13, -20), (16, -22))
    return arm(p, x, y, front, tw), front


FIGHT_CLOTH = dict(stiff=150, damp=15, seconds=0.048)


def combat_poses():
    n = 16
    poses, fronts = [], []
    for i in range(n):
        p, front = fight_arm(fight(i), i)
        wind(p, i / n, 0.8)
        if i in (2, 3, 4, 5):
            p.swap("head", "head_grit").hide("hair")
        poses.append(p)
        fronts.append(front)
    trail(poses, CLOTH, loop=True, share=0.85, **FIGHT_CLOTH)
    return poses, fronts


def combat():
    return [strike_frame(p, i, front) for i, (p, front) in enumerate(zip(*combat_poses()))]


def held(p, i, front, size, name=None, turn=0.0):
    return prop(name or f"gear{i % 3}", beyond(p, 15, front), size, turn)


def strike_frame(p, i, front):
    fire = track(i, (0, 0.8), (3, 1.0), (4.5, 1.25), (7, 1.0), (8.6, 1.5), (10, 1.1), (13, 0.8), (16, 0.8))
    ahead, behind, mid = [], [], []
    if i in (0, 1, 14, 15):
        ahead += [held(p, i, front, 0.72, f"whirl{i % 4}", -20), held(p, i, front, 0.72 if i != 1 else 0.76, "gear_blur" if i == 1 else None, -20)]
    elif i in (12, 13):
        ahead.append(held(p, i, front, 0.66 + 0.03 * (i - 12), None, -20))
    elif i == 2:
        ahead.append(held(p, i, front, 0.76, "gear_blur", -20))
    elif i == 3:
        ahead.append(held(p, i, front, 0.76, "gear_blur"))
        for r, a0, wide, color in ((74, 160, 8, (232, 96, 20)), (79, 150, 4.5, (250, 168, 40)), (71, 140, 2.5, (255, 232, 150)), (86, 132, 1.6, (246, 128, 24))):
            mid.append(Smear(arc(6, -180, r, a0, 72, wide), color, 0.9))
    elif i in (4, 5):
        x = 116 if i == 4 else 125
        behind.append(Smear([(x - 74 + 74 * u / 8, -150 + 3 * math.sin(u), 1 + 9 * u / 8) for u in range(9)], (246, 140, 30), 0.8 if i == 4 else 0.3))
        ahead.append(prop("gear_blur", (x, -150), 0.74, 0, 1.0 if i == 4 else 0.3))
    elif i in (9, 10, 11):
        ahead.append(held(p, i, front, (0.34, 0.50, 0.60)[i - 9]))
    return scene(p, i, fire, None, back=behind, front=ahead, mid=mid)


def go(a, b, u):
    return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)


# Into the fight: she plucks the gear out of the air and drops into the crouch. ------------------------------------------------------------------

def enter():
    n = 12
    first, last = idle_poses()[0], combat_poses()[0][0]
    ready = fight(0)
    poses = []
    for i in range(n):
        k = lambda *keys: track(i, *keys)  # noqa: B023,E731
        p = BODY1.pose()
        u = k((0, 0), (4, 0.12), (8.4, 1.05), (11, 1))
        for j in p.at:
            if j not in ("el_l", "ha_l", "fi_l", "fi_f", "cu_l", "cu_f", "el_r", "cu_r"):
                p.at[j] = go(first.at[j], ready.at[j], u)
        # Up on her toes first, then down; the front foot steps out, the back foot follows.
        up = k((0, 0), (2.6, -9), (4.4, -11), (8.2, 7, gather), (11, 0))
        p.shift("hips", k((0, 0), (2.6, -3), (6, 5), (11, 0)), up).turn("chest", k((0, 0), (3, -5), (7, 6), (11, 0))).turn("head", k((0, 0), (3, -4), (7, 6), (11, 0)))
        for foot, a, b in (("an_r", 2, 6.4), ("an_l", 4.5, 8)):
            s = soft((i - a) / (b - a))
            x0, x1 = first.at[foot][0], ready.at[foot][0]
            y0 = first.at[foot][1]
            q = (x0 + (x1 - x0) * s, y0 - 13 * math.sin(math.pi * s))
            p.shift(foot, q[0] - p.at[foot][0], q[1] - p.at[foot][1])
        hand = go(first.at["ha_r"], ready.at["ha_r"], u)
        book_to(p, hand[0], hand[1] + k((0, 0), (3.4, -16), (8.4, 5), (11, 0)), k((0, 0), (3.4, -7), (8, 3), (11, -4)))
        x = k((0, first.at["ha_l"][0]), (3, -58), (5, -66), (8, -66, gather), (11, -62))
        y = k((0, first.at["ha_l"][1]), (3, -214), (5, -196), (8, -124, gather), (11, -132))
        arm(p, x, y, False, k((0, 0), (3, 12), (8, -30), (11, -22)))
        poses.append(wind(p, i / 24, 0.8))
    trail(poses, CLOTH, **FIGHT_CLOTH)
    pin(poses, first, last)
    out = []
    for i, p in enumerate(poses):
        if i == 0:
            out.append(idle_frame(idle_poses()[0], 0))
            continue
        if i == n - 1:
            out.append(combat()[0])
            continue
        at, size = hover(p, 0)
        catch = soft((i - 1) / 3)
        at, size = go(at, beyond(p, 15), catch), size + 0.10 * catch
        gear = prop("gear_blur" if 5 <= i <= 8 else f"gear{i % 3}", at, size, -20 * catch)
        star, ssize, _ = circle(0)
        s = soft(i / 5)
        star = [prop(f"star{i % 3}", go(star, on_book(p, 0, -8), s), ssize * (1 - 0.7 * s))] if i < 5 else []
        out.append(scene(p, i, track(i, (0, 1), (4, 0.9), (5.5, 1.35), (11, 0.8)), None, mid=star, front=[gear]))
    return out


# A blow that fails: the gear goes out in her hand, and she holds on to the book. ----------------------------------------------------------------

def hug(p, dx=0.0, dy=0.0, turn=0.0):
    """Both arms round the book."""
    p.swap("book", "clutch").hide("hand_r", "arm_r", "cuff_r", "sleeve_l", "fore_l", "sleeve_f", "fore_f")
    p.shift("cl0", dx, dy).turn("cl1", turn)
    # What shows of the far arm behind the book.
    e = p.at["cl1"]
    p.at["el_r"] = (e[0] + 18, e[1] - 3)
    p.at["cu_r"] = (e[0] + 10, e[1] + 4)
    return p


def head(p, name):
    return p if name == "head" else p.swap("head", f"head_{name}").hide("hair") if name != "blink" else p.swap("head", "head_blink")


def failure():
    n = 20
    home, coil = idle_poses()[0], combat_poses()[0][0]
    faces = ["head", "head", "grit", "grit", "wince", "wince", "wince", "wince", "cross", "cross", "cross", "cross", "cross", "blink", "head", "head", "head", "head", "head", "head"]
    poses, fronts = [], []
    for i in range(n):
        k = lambda *keys: track(i, *keys)  # noqa: B023,E731
        # Feet: as in the fight, then home in two short steps.
        p = BODY1.pose()
        back = [k((0, 0), (12.5, 0), (15, 1)), k((0, 0), (14.5, 0), (17, 1))]
        p.shift("an_r", STEP * (1 - back[0]), -9 * math.sin(math.pi * back[0])).shift("an_l", BACK * (1 - back[1]), -7 * math.sin(math.pi * back[1]))
        hx = k((0, -8), (1.4, -13), (3, 10), (4, -6, gather), (5, -24, quick), (6.5, -20), (9, -14), (11.5, -12), (14, -2), (19, 0))
        hy = k((0, 22), (1.4, 27), (3, 19), (4, 14), (5, 17), (6.5, 27), (9, 19), (11.5, 13), (13, 12), (14.6, -4), (17, 1), (19, 0))
        lean = k((0, 4), (1.4, 0), (3, 11), (4, -3), (5, -13, quick), (6.5, 10), (9, 8), (11.5, 5), (13, 7), (14.6, -5), (17, 1), (19, 0))
        nod = k((0, 3), (1.4, 6), (3, 4), (4, -3), (5, -9, quick), (6.5, 14), (9, 0), (10.2, -8), (11, 7), (11.8, -6), (13, 9), (14.6, -6), (17, 1), (19, 0))
        p.shift("hips", hx + home.at["hips"][0] - p.at["hips"][0] if i > 16 else hx, hy).turn("chest", lean).turn("head", nod)
        front = False
        if i <= 4:
            twist = k((0, -6), (1.4, -9), (3, 6), (4, 0))
            p.shift("sh_l", twist, -0.15 * twist).shift("sh_r", -0.4 * twist)
            book_to(p, k((0, 72), (1.4, 74), (3, 72), (4, 50)) + hx * 0.55, k((0, -190), (1.4, -186), (3, -196), (4, -186)) + hy * 0.5, k((0, -4), (3, -6), (4, 4)))
            front = i == 3 or i == 4
            arm(p, k((0, -62), (1.4, -66), (2, -46), (3, 30), (4, 52)), k((0, -132), (1.4, -138), (2, -112), (3, -124), (4, -184)), front, k((0, -22), (2, 10), (3, 10), (4, 0)))
        elif i <= 12:
            hug(p, k((5, -4), (6.5, 1), (12, 0)), k((5, -6), (6.5, 3), (9, 0), (12, 1)), k((5, -9), (6.5, 6), (9, 0), (12, 0)))
        else:
            r, l = home.at["ha_r"], home.at["ha_l"]
            book_to(p, k((13, 44), (14.6, 70, quick), (17, r[0])), k((13, -178), (14.6, -190, quick), (17, r[1])), k((13, 10), (14.6, -9), (17, 0)))
            front = i == 13
            arm(p, k((13, 40), (14, -16), (15.4, -56), (17, -46), (19, l[0])), k((13, -200), (14, -170), (15.4, -196), (17, -178), (19, l[1])), front, k((13, 0), (15.4, 14), (19, 0)))
        poses.append(head(wind(p, i / 20, 0.8), faces[i]))
        fronts.append(front)
    trail(poses, CLOTH, stiff=130, damp=13, seconds=0.07, share=0.9)
    pin(poses, coil, home, 3)
    fire = lambda i: track(i, (0, 0.8), (2, 0.9), (4, 0.5), (5, 0.1), (8, 0.0), (11, 0.15), (12, 0.4), (14, 1.55, quick), (17, 1.0), (19, 1.0))  # noqa: E731
    floor = [(5, 60, -96, 40), (6, 74, -23, 130), (7, 84, -40, 190), (8, 92, -20, 236), (9, 95, -19, 250)]
    out = []
    for i, (p, front) in enumerate(zip(poses, fronts)):
        if i == 0:
            out.append(combat()[0])
            continue
        if i == n - 1:
            out.append(idle_frame(home, 0))
            continue
        back, near = [], []
        if i in (1, 2, 3, 4):
            q = beyond(p, 15, front)
            near.append(held(p, i, front, 0.72, "gear_blur" if i == 1 else "gear0" if i == 2 else "gear_dead", -20 if i < 3 else 10))
            if i > 1:
                near.append(prop(f"puff{i - 2}", (q[0] - 4, q[1] - 14 - 7 * (i - 2)), 0.7))
        for f, x, y, a in floor:
            if f == i:
                near.append(prop("gear_dead", (x, y), 0.66, a))
        if i in (10, 11, 12, 13):
            near.append(prop("gear_dead", (95, -19), 0.66, 250, (0.95, 0.75, 0.45, 0.15)[i - 10]))
        if 5 <= i <= 12:
            for late in (0, 1.5):
                a = ((i - 5) / 3 + late / 3) % 1
                q = (p.at["cl0"][0] + 54 + 34 * a + 4 * math.sin(a * 5 + late), p.at["cl0"][1] - 2 - 50 * a)
                near.append(prop(f"puff{min(int(a * 3), 2)}", q, 0.42 + 0.2 * a, 30 * a, 1 - 0.4 * a))
        if i >= 14:
            palm = track(i, (14, 0.35), (16, 1.12), (18, 1.0))
            at, size = hover(p, 0)
            near.append(prop(f"gear{i % 3}", go(on_book(p, 0, -24), at, soft((i - 14) / 3)), size * palm))
            star, ssize, _ = circle(0)
            if i >= 15:
                near.append(prop(f"star{i % 3}", go(on_book(p, 0, -20), star, soft((i - 15) / 3.5)), ssize * soft((i - 14) / 3)))
        out.append(scene(p, i, fire(i) if not 5 <= i <= 12 else 0, None, back=back, front=near))
    return out


# A win: she tosses the gear up, catches it on one finger, and drops it back into the book. ---------------------------------------------------

def celebrate():
    n = 20
    home, before = idle_poses()[0], combat_poses()
    poses = []
    faces = ["head", "head", "head", "head", "head", "head", "head", "laugh", "laugh", "laugh", "laugh", "laugh", "laugh", "laugh", "laugh", "head", "blink", "head", "head", "head"]
    for i in range(n):
        k = lambda *keys: track(i, *keys)  # noqa: B023,E731
        p = BODY1.pose()
        f = [k((0, 0), (1.6, 0), (4, 1)), k((0, 0), (3, 0), (5, 1))]
        p.shift("an_r", STEP * (1 - f[0]) + k((0, 0), (5, 6), (14, 6), (17, 0)), -10 * math.sin(math.pi * f[0])).shift("an_l", BACK * (1 - f[1]), -8 * math.sin(math.pi * f[1]))
        jump = k((7.2, 0), (9, 1, quick), (10.6, 0, gather))
        p.shift("an_r", 0, -13 * jump).shift("an_l", 0, -9 * jump)
        hx = k((0, -8), (1.2, -10), (3, 4), (6, 0), (7.2, 0), (9, 8), (11, 5), (13, 9), (15, 3), (19, 0))
        hy = k((0, 22), (1.2, 28), (3, -6, quick), (5, -6), (6, -4), (7.2, 13, gather), (9, -15, quick), (10.8, 6, gather), (12, -2), (13, -4), (14.4, 7), (16, -2), (19, 0))
        lean = k((0, 4), (1.2, 8), (3, -7), (6, -8), (7.2, -3), (9, -9), (11, -7), (13, -10), (14.4, 5), (16, 1), (19, 0))
        nod = k((0, 3), (1.2, 6), (3, -14), (6, -12), (7.2, 4), (9, -9), (10, -4), (11, -9), (12, -4), (13, -8), (14.4, 9), (16, 5), (19, 0))
        p.shift("hips", hx, hy).turn("chest", lean).turn("head", nod)
        r, l = home.at["ha_r"], home.at["ha_l"]
        book_to(p, k((0, 68), (1.2, 64), (3, 76), (6, 78), (7.2, 72), (9, 84), (11, 81), (13, 84), (14.4, 66), (16, r[0])),
                k((0, -179), (1.2, -168), (3, -186), (6, -182), (7.2, -160), (9, -176), (11, -172), (13, -176), (14.4, -192), (16, r[1])),
                k((0, -4), (3, 6), (6, 8), (7.2, 0), (9, 14), (13, 14), (14.4, -6), (16, 0)))
        x = k((0, -62), (1.2, -66), (2.4, -64, gather), (4, -50), (6, -50), (7.2, -56), (9, -48), (11, -50), (12.6, -56), (13.6, -34, gather), (15, -44), (17, -50), (19, l[0]))
        y = k((0, -132), (1.2, -124), (2.4, -210, gather), (4, -272), (6, -270), (7.2, -240, gather), (9, -284, quick), (11, -264), (12.6, -262), (13.6, -284, gather), (15, -250), (17, -184), (19, l[1]))
        arm(p, x, y, False, k((0, -22), (1.2, -30), (3, 20), (4, -30), (12.6, -40), (13.6, 10), (16, 6), (19, 0)))
        poses.append(head(wind(p, i / 20, 0.9), faces[i]))
    trail(poses, CLOTH, stiff=110, damp=12, seconds=0.08, share=0.9)
    pin(poses, before[0][15], home, 3)
    out = []
    for i, p in enumerate(poses):
        if i == 0:
            out.append(combat()[15])
            continue
        if i == n - 1:
            out.append(idle_frame(home, 0))
            continue
        near = []
        tip = beyond(p, 25)
        top = (tip[0], tip[1] - 7)
        if i <= 2:
            near.append(held(p, i, False, 0.74, "gear_blur" if i == 2 else None, -20))
        elif i <= 6:
            fly = {3: (-60, -304), 4: (-56, -331), 5: (-54, -332), 6: (-55, -314)}[i]
            near.append(prop(f"spin{i % 3}", fly, 0.74))
        elif i <= 13:
            tilt = 20 + 7 * math.sin(i * 1.9)
            near += [prop(f"whirl{i % 4}", top, 0.92, tilt), prop(f"gear{i % 3}", top, 0.92, tilt)]
        elif i <= 15:
            q = (2, -330) if i == 14 else (p.at["bk1"][0] - 6, p.at["bk1"][1] - 52)
            near.append(prop("gear_blur", q, 0.80 if i == 14 else 0.62, 24 if i == 14 else 60))
        palm = track(i, (15, 0.0), (15.9, 0.4), (17.4, 1.1), (18.4, 1.0)) if i >= 16 else 0
        if palm:
            at, size = hover(p, 0)
            near.append(prop(f"gear{i % 3}", go(on_book(p, 0, -24), at, soft((i - 15) / 2.6)), size * palm))
            star, ssize, _ = circle(0)
            near.append(prop(f"star{i % 3}", go(on_book(p, 0, -20), star, soft((i - 15) / 3)), ssize * soft((i - 15) / 2.6)))
        out.append(scene(p, i, track(i, (0, 0.8), (7, 1.0), (9, 1.35), (13, 1.2), (15, 0.8), (16, 1.7, quick), (17, 1.1), (19, 1.0)), None, front=near))
    return out


DRAWINGS = {"idle": BODY1, "prop": PROPS}
CLIPS = {"idle": idle, "combat_enter": enter, "combat": combat, "failure": failure, "celebrate": celebrate}
