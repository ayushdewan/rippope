"""The Great Cone: the hermit of all hermits, who has moved into the works itself. A cone as high as a church with a fire in every arch around its
foot, a gallery, and the flames at the top held in by a crown. It has six pairs of tongs, and six irons in the fire.

It is made like the hermit in crab.py, whose tongs, eyes, legs and fire door it has in a larger size: `K` is how much larger.
"""

from __future__ import annotations

import functools
import math

import numpy as np

from crab import (BRICKS, FACE, GRIP, JAW, LONG, NONE, SHEET, SPRING, VIEW, WIDE, angles, arch, arm, at, bar, breath, courses, eye, flash, hearth,
                  leg,
                  outline, shown, smoke_ring, strap, way)
from kit import TAU, Foe, aim, curve, move, reach, scale, stuff, turn, unit, v
from steam import drift, wisp
from still import play, through

K = 1.22
EYES = 1.42  # how much larger the eyes are
AXIS = 18.0  # its face looks past the hero, a little toward the viewer
CONE = [(2.12, 0.06), (2.12, 0.8), (2.04, 1.55), (1.86, 2.4), (1.58, 3.3), (1.3, 4.1), (1.06, 4.85), (0.94, 5.4)]
TOP = 5.42
PORCH = 2.5  # how far the mouth stands out in front
MOUTH = move(-PORCH, 0, 0.32) @ FACE
BIG = scale(1.36, 1.25, 1.25)  # of the fire door
BAYS = (58.0, 102.0, -58.0, -102.0)  # the other fires, in degrees from the mouth toward the viewer
GALLERY = 3.98


def bay(deg):
    """The frame of one of the arches around the foot: the middle of its sill."""
    return turn("z", deg) @ move(-2.24, 0, 0.2) @ FACE


# The tongs in order: near front, near middle, near back, far front, far middle, far back. Where the shoulder is on the plate, in degrees from
# the hero's direction toward the viewer; the fire that its iron lies in, and where in that fire
SIDES = (-1, -1, -1, 1, 1, 1)
SHOULDERS = [v(-2.0 * math.cos(math.radians(a)), -2.0 * math.sin(math.radians(a)), -0.02) for a in (47, 104, 150, -9, -69, -113)]
FIRES = [(MOUTH, 0.52, 0.52), (bay(BAYS[0]), 0.1, 0.42), (bay(BAYS[1]), 0.1, 0.42), (MOUTH, -0.46, 0.52), (bay(BAYS[2]), -0.1, 0.42),
         (bay(BAYS[3]), -0.1, 0.42)]
FACING = [AXIS, AXIS + BAYS[0], AXIS + BAYS[1], AXIS, AXIS + BAYS[2], AXIS + BAYS[3]]

REST = dict(
    body=(0.0, 0.0, 1.12), pitch=0.0, roll=0.0, lean=6.0,
    near_feet=((-1.25, -2.55, 0.0), (0.45, -2.95, 0.0), (1.95, -2.3, 0.0)), far_feet=((-1.6, 2.4, 0.0), (0.1, 2.8, 0.0), (1.7, 2.5, 0.0)),
    # As with the small one: where the rivet is, seen from the body, up, away from the viewer, how far they gape, how far they lie on their side
    arms=((-3.2, -1.55, -0.15, 2.0, 14.0, 16.0, 0.0), (0.95, -2.95, 1.5, 124.0, 36.0, 15.0, 0.0), (1.9, -1.5, 3.3, 101.0, 36.0, 17.0, 0.0),
          (-2.95, 1.5, 0.95, 32.0, 32.0, 16.0, 0.0), (-1.7, 2.35, 2.35, 60.0, 36.0, 16.0, 0.0), (-0.3, 2.35, 3.35, 84.0, 36.0, 17.0, 0.0)),
    door=104.0, fire=1.0, flame=0.0, fold=0.0, stalks=(0.62, 0.62), look=(3.0, 28.0), lids=0.32, brow=22.0,
    slip=0.0, hold=0,  # who has the irons: 0 the fires, 1 the tongs, 2 the two of the mouth lie on the floor
    irons=((0.0, 0.0),) * 6,  # which way they point in the tongs: up, and away from the viewer
    loose=((0.0,) * 5,) * 2,
    heat=1.0, blaze=1.25,  # how high the flames are at the top
    jump=0.0, tip=0.0,  # of the crown, while it is on
    crown=(0.0, 0.0, 0.0, 0.0, 0.0), off=0,  # where it is when it has come off, and how it is turned: over, and around itself
    ring=0.0, steam=(), breath=0.0, blow=0.0, burst=0.0, rubble=0.0, melt=0.0,
)
PUFFS = dict(top=(0.4, 0.9, 40), top2=(-0.2, 1.0, 100), mouth=(-1.1, 0.9, 145), left=(-0.7, 0.25, 170), right=(0.5, 0.35, 15))


def stand(p):
    body = move(*p["body"]) @ turn("x", p["roll"]) @ turn("y", p["pitch"])
    return body, body @ move(0.35, 0, 0.12) @ turn("z", AXIS) @ turn("y", p["lean"])


# ---------------------------------------------------------------------------------------------------------------------
# The works
# ---------------------------------------------------------------------------------------------------------------------
def stone(z, a):
    """Bands of white stone in the red bricks: the chance of one is 1 or 0. Between two of them a row of diamonds."""
    lozenge = abs(z - 2.62) / 0.5 + abs((a / TAU * 9) % 1.0 - 0.5) / 0.3
    return 1.0 if any(abs(z - q) < 0.125 for q in (1.72, 3.5, 4.55)) or lozenge < 1 or z > 5.1 else 0.0


def crown(f):
    """The iron crown that holds the flames together, its foot at the origin."""
    f.lathe("gilt", [(0.98, 0.0), (1.12, 0.0), (1.15, 0.07), (1.09, 0.12), (1.11, 0.34), (1.17, 0.38), (1.15, 0.45), (1.0, 0.45), (0.96, 0.4)], 40)
    f.lathe("hole", [(0.97, 0.02), (0.95, 0.42)][::-1], 40)
    for i in range(9):
        a = i / 9 * TAU
        with f.frame(turn("z", math.degrees(a)), move(1.07, 0, 0.42), turn("y", 90), turn("z", 90)):
            f.plate("gilt", [(-0.3, 0.0), (0.3, 0.0), (0.17, 0.2), (0.0, 0.62), (-0.17, 0.2)], 0.09)
        with f.frame(turn("z", math.degrees(a)), move(1.07, 0, 0)):
            f.ball("gilt", (0, 0, 1.08), 0.1, 12)
            f.ball("lake" if i % 2 else "glass2", (0.07, 0, 0.23), (0.05, 0.12, 0.09), 12)


def blaze(f, p, where):
    """The flames above the crown, on the sheet. They lean and stretch like those in the mouth."""
    lit, w = p["fire"] > 0.3 and p["blaze"] > 0.02, p["flame"] * TAU
    with f.named("blaze"), f.frame(move(*where), SHEET):
        for j, (mat, k) in enumerate((("coal", 1.0), ("ember", 0.8), ("fire", 0.58), ("glow", 0.34))):
            with f.frame(shown(lit), scale(1.0, max(p["blaze"], 0.05), 1.0)):
                for i in range(5):
                    x = (i - 2) * 0.36
                    h = k * ((1.0, 1.5, 2.0, 1.62, 1.1)[i] + 0.16 * math.sin(w + i * 2.2) + 0.09 * math.sin(2 * w + i))
                    sway, b = 0.16 * math.sin(w + i * 1.4) - 0.05 * (i - 2) + 0.14, 0.27 * (0.5 + 0.5 * k)
                    f.plate(mat, [(x + dx + sway * lean, h * up) for dx, lean,
                                  up in ((b, 0, 0), (b * 1.1, 0, 0.18), (b * 0.75, 0.3, 0.42), (b * 0.3, 0.9, 0.74), (0, 1.5, 1),
                                         (-b * 0.25, 0.7, 0.68),
                                         (-b * 0.7, 0.2, 0.4), (-b * 1.1, 0, 0.18), (-b, 0, 0))], 0.02, 0.05 * j + 0.012 * (i % 2))


def fireplace(f, p, k):
    """One of the arches around the foot, with crucibles in the glow of its fire."""
    lit, w = p["fire"] > 0.3, p["flame"] * TAU + 1.7 * k
    arch(f, 0.52, 0.78, -0.08, 0.72, 0.6, 0, bricks=11, jambs=3, seed=30 + k)
    for mat, on in (("coal", lit), ("hole", not lit)):
        with f.frame(shown(on)):
            f.plate(mat, outline(0.54, -0.06, 0.72), 0.03, -0.5)
    for mat, on, tall, z in (("ember", lit, 1.0, -0.42), ("fire", lit, 0.72, -0.38), ("glow", lit, 0.42, -0.34)):
        with f.frame(shown(on)):
            for i in range(3):
                x, b = (i - 1) * 0.3, 0.19 * (0.6 + 0.4 * tall)
                h, sway = tall * ((0.72, 0.98, 0.8)[i] + 0.08 * math.sin(w + i * 2.1)), 0.06 * math.sin(w + i * 1.3)
                f.plate(mat, [(x + b, 0), (x + b * 0.8 + sway * 0.3, h * 0.4), (x + sway * 1.3, h), (x - b * 0.7 + sway * 0.3, h * 0.45), (x - b, 0)],
                        0.02, z)
    f.block("iron", (1.3, 0.12, 0.5), (0, -0.05, -0.08), 0.02)
    for x in (-0.24, 0.24):
        with f.frame(move(x, 0.01, -0.12), turn("x", -90)):
            f.lathe("pot", [(0.1, 0), (0.17, 0.05), (0.2, 0.2), (0.17, 0.34), (0.2, 0.37), (0.15, 0.37), (0.14, 0.3)], 18)
            for mat, on in (("glow", lit), ("soot2", not lit)):
                with f.frame(shown(on)):
                    f.lathe(mat, [(0.15, 0.32), (0.02, 0.34)], 16)


def works(f, p):
    """The cone, its foot at the origin and its mouth toward -x."""
    f.lathe("iron", [(0.2, -0.08), (2.16, -0.08), (2.24, 0.0), (2.16, 0.09), (0.2, 0.09)], 56)
    near = lambda a, deg, w: abs((a - math.pi - math.radians(deg) + math.pi) % TAU - math.pi) < w
    courses(f, CONE, 0.26, [(0, 28), (1.9, 24), (2.9, 20), (3.7, 16), (4.6, 12)], stone,
            gap=lambda a, z: z < 1.5 and near(a, 0, 0.4) or z < 1.1 and any(near(a, deg, 0.2) for deg in BAYS))
    for r, z, slope in ((2.15, 1.36, 0.15), (1.77, 2.98, 0.35)):
        strap(f, r, z, slope, 268, 0.11)
    # The gallery, with a rail and lamps
    f.lathe("iron", [(1.3, GALLERY - 0.3), (1.64, GALLERY - 0.06), (1.72, GALLERY - 0.06), (1.72, GALLERY + 0.05), (1.2, GALLERY + 0.05)], 48)
    for i in range(16):
        a = (i + 0.5) / 16 * TAU
        c, s = math.cos(a), math.sin(a)
        f.rod("iron", (1.66 * c, 1.66 * s, GALLERY), (1.66 * c, 1.66 * s, GALLERY + 0.42), 0.035, segs=8)
        f.ball("brass", (1.66 * c, 1.66 * s, GALLERY + 0.46), 0.065, 10)
    for z in (0.22, 0.42):
        with f.frame(move(0, 0, GALLERY + z)):
            f.ring("brass", 1.66, 0.032, segs=48, thin=8)
    # The rim
    f.lathe("stone", [(0.9, TOP - 0.06), (1.06, TOP - 0.02), (1.1, TOP + 0.08), (1.1, TOP + 0.2), (0.8, TOP + 0.2)], 36)
    f.lathe("hole", [(0.84, TOP + 0.205), (0.04, TOP + 0.2)], 24)
    for k, deg in enumerate(BAYS):
        with f.frame(bay(deg)):
            fireplace(f, p, k)
    with f.frame(MOUTH):
        with f.frame(move(0, 0, -0.03)):
            arch(f, 1.09, 1.42, -0.16, SPRING * 1.25, 1.0, 0, bricks=15, jambs=4, seed=8)
            f.plate("stone", [(-0.2, 1.8), (0.2, 1.8), (0.3, 2.34), (-0.3, 2.34)], 0.36, -0.08)  # the keystone
        with f.frame(BIG):
            hearth(f, p)


def in_fire(k, p):
    """Where the cold end of an iron is while it lies in its fire, and which way it points."""
    m, x, y = FIRES[k]
    m = stand(p)[1] @ m
    d = unit(v(-0.55 * x, -0.2, -1.0))
    return at(m, *(v(x * 1.25, y, 0.96) + d * p["slip"])), m[:3, :3] @ d


TOWARD = v(SHEET[1, 0], -SHEET[0, 0], 0)  # from the creature to the viewer, along the floor
POOL = v(-3.0, -1.6, 0)
# Where the melt heaps up around that place, to the right and toward the viewer, how wide and how high, when it gets there and when it is cold
LOBES = ((0.0, 0.0, 1.0, 0.56, 0.12, 9.0), (-0.8, 0.2, 0.7, 0.42, 0.25, 0.95), (0.85, 0.2, 0.72, 0.43, 0.25, 1.1), (0.15, 0.7, 0.8, 0.26, 0.35, 0.9),
         (-1.5, 0.45, 0.46, 0.2, 0.45, 0.72), (1.55, 0.5, 0.5, 0.21, 0.5, 0.78), (-0.6, 0.95, 0.42, 0.17, 0.55, 0.8))


def melt(f, house, t):
    """What was in the furnace runs out over the sill, heaps up on the floor and grows cold from the edge."""
    def cooling(q):
        return 0 if q < 0.3 else 1 if q < 0.55 else 2 if q < 0.9 else 3

    colors = ("fire", "ember", "coal", "slag")
    with f.named("melt"):
        run = min(t / 0.18, 1.0)
        m = house @ MOUTH
        way_ = curve([at(m, 0.05, 0.2, -0.1), at(m, 0.05, 0.2, 0.5), at(m, 0.02, 0.02, 0.95), at(m, 0, -0.45, 1.3), (*(at(m, 0, 0, 1.55)[:2]), 0.2)],
                     19)
        path = way_[0] + (way_ - way_[0]) * max(run, 1e-3)
        for q, mat in enumerate(colors):
            with f.frame(shown(t > 0 and q == cooling(max(t - 0.25, 0.0)))):
                f.ribbon(mat, path, 0.95 + 0.14 * np.sin(np.arange(19) * 0.9), 0.2, side=m[:3, 0])
        for k, (x, y, r, high, comes, cold) in enumerate(LOBES):
            grow = min(max((t - comes) / 0.3, 0.0), 1.0)
            grow = 1 - (1 - grow) ** 2
            now = cooling(max(t - comes, 0.0) * 0.9 / cold)
            with f.frame(move(*(POOL + SHEET[:3, 0] * x * (0.4 + 0.6 * grow) + TOWARD * y)),
                         scale(max(grow, NONE), None, max(0.4 + 0.6 * grow if grow else 0.0, NONE))):
                for q, mat in enumerate(colors):
                    with f.frame(shown(q == now)):
                        f.lathe(mat, [(r, 0), (r * 1.02, high * 0.3), (r * 0.9, high * 0.68), (r * 0.6, high * 0.92), (0.02, high)], 24, crease=170)


def rubble(f, t, top):
    """Bricks that the crown takes along."""
    for i, (x, y, spin, face, wait) in enumerate(((1.6, -2.6, 200, 20, 0.0), (-0.9, -3.0, -260, -35, 0.08), (2.4, -1.9, 300, 65, 0.16),
                                                  (-2.2, -2.5, 180, 10, 0.12))):
        q = min(max((t - wait) / (1 - wait), 0.0), 1.0)
        fly, hop = min(q / 0.6, 1.0), min(max((q - 0.6) / 0.4, 0.0), 1.0)
        end = v(x, y, 0.15)
        to = top + (end - top) * v(fly, fly, fly**2) + v(0, 0, 0.35 * math.sin(math.pi * hop))
        with f.passing(move(*to), turn("z", face), turn("y", spin * (1 - fly) + 40 * math.sin(math.pi * hop)), shown(q > 0.01)):
            f.block(("brick", "soot", "brick3", "brick")[i], (0.56, 0.32, 0.29), bevel=0.02)


# ---------------------------------------------------------------------------------------------------------------------
# All of it
# ---------------------------------------------------------------------------------------------------------------------
HIPS = ((-0.95, 1.5), (0.25, 1.72), (1.3, 1.35))


def cone(**pose):
    p = {**REST, **pose}
    f = Foe()
    body, house = stand(p)
    with f.frame(house):
        works(f, p)
    for s, stalk in zip((-1, 1), p["stalks"]):
        base, to = v(-2.02, s * 0.78, 2.16), unit(v(-0.3, s * 0.14, 1.0))
        with f.frame(scale(EYES)):
            eye(f, p, at(house, *base) / EYES, house[:3, :3] @ to, s)
    # The plate that everything hangs on
    with f.frame(body):
        with f.frame(scale(1.0, 0.94, 1.0)):
            f.lathe("iron", [(0.1, -0.38), (1.3, -0.35), (1.95, -0.18), (2.14, 0.0), (2.12, 0.12), (0.1, 0.13)], 48)
            f.lathe("brass", [(2.04, -0.05), (2.18, -0.05), (2.2, 0.05), (2.04, 0.05)], 48)
        for i in range(5):
            a = math.radians(4 + i * 26)
            f.rivets("brass", [(-2.02 * math.cos(a), -1.9 * math.sin(a), 0.1)], 0.07)
    for s, feet, home in ((-1, p["near_feet"], REST["near_feet"]), (1, p["far_feet"], REST["far_feet"])):
        for (hx, hy), foot, foot0 in zip(HIPS, feet, home):
            hip0, hip = v(*REST["body"]) + v(hx, s * hy, -0.12), at(body, hx, s * hy, -0.12)
            foot0, foot = v(*foot0), v(*foot)
            knee0 = hip0 + (foot0 - hip0) * 0.5 + v(0, s * 0.25, 1.15)
            knee, foot = reach(hip0, knee0, foot0, hip, foot)
            knee = hip + turn(foot - hip, s * p["fold"] * (68 if hx < 0.5 else -68))[:3, :3] @ (knee - hip)
            with f.frame(scale(K)):
                leg(f, hip / K, knee / K, foot / K)
    # Six pairs of tongs, and what they hold
    here, held = v(*p["body"]), []
    for s, base, spec in zip(SIDES, SHOULDERS, p["arms"]):
        shoulder = at(body, *base)
        out = unit(v(base[0] * 0.35, base[1], 0) + v(0, s * 0.4, 0))
        spec = (*((here + v(*spec[:3])) / K), *spec[3:])
        with f.frame(scale(K)):
            held.append(scale(K) @ arm(f, shoulder / K, spec, s, out + v(0, 0, 0.35 * (1 - spec[6] / 80))))
    tips = []
    for k in range(6):
        if p["hold"] == 1:
            d = way(*p["irons"][k])
            cold = at(held[k], JAW - 0.03, 0, 0) - d * GRIP * K
        elif p["hold"] == 2 and k % 3 == 0:
            cold, d = v(*p["loose"][k // 3][:3]), way(*p["loose"][k // 3][3:])
        else:
            cold, d = in_fire(k, p)
        with f.named("iron"), f.frame(aim(cold, d, up=(0, 1, 0)), scale(K)):
            bar(f, p)
        tips.append((cold + d * LONG * K, d))
    # The crown and what burns in it
    flue = at(house, 0, 0, TOP + 0.2)
    x, y, z, over, spin = p["crown"]
    there = (move(x, y, z), turn("z", spin), turn("y", over)) if p["off"] else (house, move(0, 0, TOP + 0.2 + p["jump"]), turn("x", p["tip"]))
    with f.named("crown"), f.passing(*there):  # it takes its light from where it is, or it would be dark when it falls
        crown(f)
    blaze(f, p, flue + v(0, 0, 0.05))
    mouth = at(house @ MOUTH, 0, 0.62, 0.2)
    smoke_ring(f, drift(SHEET, flue, 0.12 * p["ring"], -0.1 + 1.5 * (1 - (1 - p["ring"]) ** 1.6)), p["ring"])
    now = {w: (a, z) for w, a, z in p["steam"]}
    for k, (w, (right, up, blown)) in enumerate(PUFFS.items()):
        a, size = now.get(w, (0.5, 0.0))
        start = dict(top=flue, top2=flue, mouth=mouth, left=v(-2.4, -2.0, 0.4), right=v(1.6, -2.4, 0.35))[w]
        wisp(f, SHEET, drift(SHEET, start, right * a, up * a), size, a, seed=k + 3, lean=blown)
    breath(f, p, mouth)
    for k in (0, 3, 4, 5):
        flash(f, p["burst"], *tips[k])
    rubble(f, p["rubble"], flue)
    melt(f, house, p["melt"])
    return f


# ---------------------------------------------------------------------------------------------------------------------
# How it moves
# ---------------------------------------------------------------------------------------------------------------------
def shift(spec, *by):
    return tuple(a + b for a, b in zip(spec, by + (0.0,) * len(spec)))


ORDER = (3, 4, 5, 2, 1, 0)  # the click goes around from the far front over the back to the near front


def idle(i):
    """The fires breathe, and once in every round a click runs through all six pairs of tongs, like fingers on a table."""
    w = i / 24 * TAU
    s, late = math.sin(w), math.sin(w - 0.7)
    x, y, z = REST["body"]
    arms = []
    for k, a in enumerate(REST["arms"]):
        click = {0: -6.0, 1: -14.0, 2: -5.0}.get(i - 5 - 2 * ORDER.index(k), 0.0)
        own = math.sin(w - 0.9 * k)
        arms.append(shift(a, 0.0, 0.0, 0.03 * own, 1.8 * math.sin(w - 0.9 * k - 0.6) - (4.0 if click < -10 else 0.0), 0.0, click))
    return dict(body=(x, y, z + 0.018 * s), lean=REST["lean"] + 0.3 * late, door=REST["door"] + 3.0 * late, fire=1.0 + 0.12 * s, flame=i / 24,
                arms=tuple(arms),
                blaze=1.25 + 0.06 * late, lids={20: 0.65, 21: 0.97, 22: 0.6}.get(i, REST["lids"]))


START = {**REST, **idle(0)}


def act(i, poses, **fixed):
    return {**START, **play(i, START, poses, **fixed)}


def grip(k, pose, up=30.0, gape=4.0):
    """How the tongs have to be held to take their iron out of the fire."""
    p = {**START, **pose}
    cold, d = in_fire(k, p)
    away = (20.0 if k < 3 else -20.0) - FACING[k]
    return (*(cold + d * GRIP * K - way(up, away) * (JAW - 0.03) * K - v(*p["body"])), up, away, gape, 0.0)


def lance(pose, right, high, near, up, iron, away=36.0):
    """How they are held to bring the end of an iron to a place: how far to the right on the sheet, how high, and how far toward the viewer."""
    flat = v(-SHEET[1, 0], SHEET[0, 0], 0) * -1
    tip = SHEET[:3, 0] * right + flat * near + v(0, 0, high)
    return (*(tip - way(iron, away) * (LONG - GRIP) * K - way(up, away) * (JAW - 0.03) * K - v(*pose["body"])), up, away, 4.0, 0.0), (iron, away)


def hit(i):
    """Down with the house, the door shut and the crown in the air; six pairs of tongs close before the face like a fence. Then it looks through."""
    x, y, z = START["body"]
    fence = ((-2.75, -1.6, 0.6, 82.0, 30.0, 3.0, 0.0), (-1.2, -2.85, 0.75, 98.0, 36.0, 3.0, 0.0), (1.3, -2.0, 2.2, 112.0, 36.0, 3.0, 0.0),
             (-2.9, 1.1, 0.7, 84.0, 36.0, 3.0, 0.0), (-2.1, 2.1, 1.3, 90.0, 36.0, 3.0, 0.0), (-0.6, 2.4, 2.3, 96.0, 36.0, 3.0, 0.0))
    duck = dict(body=(x + 0.1, y, z - 0.4), lean=11.0, pitch=2.0, arms=fence, door=18.0, stalks=(0.1, 0.1), lids=0.9, slip=1.1, fire=1.2, blaze=0.5,
                jump=0.25)
    shut = {**duck, "body": (x + 0.1, y, z - 0.52), "lean": 3.0, "pitch": 0.0, "door": 0.0, "stalks": (0.0, 0.0), "lids": 0.97, "slip": 1.2,
            "blaze": 0.35, "jump": 0.55, "tip": 9.0}
    wait = {**shut, "body": (x + 0.08, y, z - 0.46), "lean": 7.0, "jump": 0.0, "tip": 7.0, "blaze": 0.6}
    peek = {**shut, "body": (x + 0.04, y, z - 0.28), "lean": 6.0, "door": 22.0, "stalks": (0.5, 0.08), "lids": 0.42, "slip": 0.8, "jump": 0.0,
            "tip": 5.0, "blaze": 1.3,
            "arms": (shift(fence[0], 0.1, -0.5, -0.4, -40, 0, 9), *fence[1:3], *(shift(a, 0, 0, 0, -8, 0, 5) for a in fence[3:]))}
    out = dict(body=(x, y, z - 0.05), door=88.0, stalks=(0.68, 0.5), lids=0.2, slip=0.15, blaze=1.2)
    t = i / 7
    return act(i, [(0, {}), (1, duck), (2, shut), (4, wait), (5, peek), (6, out), (7, {})], flame=2 * t % 1.0,
               steam=[(w, (i - a) / long, size) for w, a, long,
                      size in (("top", 1.2, 5.6, 0.7), ("left", 1.2, 4.6, 0.5), ("right", 1.2, 4.6, 0.5)) if 0 < (i - a) / long < 1])


def strike(i):
    """Every pair of tongs takes its iron out of the fire. For a moment it stands with all of them in the air; then they come down, four at once."""
    x, y, z = START["body"]
    nf, ff = START["near_feet"], START["far_feet"]
    take = dict(body=(x + 0.02, y, z - 0.08), pitch=1.0, door=118.0, fire=1.25, lids=0.42, blaze=0.8)
    take["arms"], fires = tuple(grip(k, take) for k in range(6)), [angles(in_fire(k, {**START, **take})[1]) for k in range(6)]
    # The way back into the fire is the same in the other direction
    rear = dict(body=(x + 0.15, y, z + 0.05), pitch=7.0, lean=4.0, door=74.0, fire=0.8, blaze=0.55, lids=0.5, brow=30.0, look=(2.0, 18.0),
                arms=((-2.1, -2.35, 0.1, 12.0, 30.0, 4.0, 0.0), (0.7, -2.95, 1.7, 118.0, 36.0, 4.0, 0.0), (1.85, -1.5, 3.3, 104.0, 36.0, 4.0, 0.0),
                      (-2.35, 1.7, 1.9, 56.0, 34.0, 4.0, 0.0), (-1.5, 2.35, 2.75, 72.0, 36.0, 4.0, 0.0), (-0.3, 2.35, 3.4, 86.0, 36.0, 4.0, 0.0)),
                irons=((24.0, 30.0), (102.0, 36.0), (80.0, 36.0), (86.0, 34.0), (90.0, 36.0), (92.0, 36.0)),
                near_feet=(shift(nf[0], -0.2, 0, 0.45), *nf[1:]))
    land = dict(body=(x - 0.55, y, z - 0.16), pitch=-8.0, lean=11.0, door=128.0, fire=1.5, blaze=1.5, lids=0.24, brow=32.0, look=(0.0, 16.0),
                near_feet=(shift(nf[0], -0.75), *nf[1:]), far_feet=(shift(ff[0], -0.55), *ff[1:]))

    def volley(pose, push, drop):
        a, b = zip(lance(pose, LEFT - push, 0.95 - drop * 0.3, 1.9, -4.0, 0.0), ((0.4, -2.9, 2.0, 96.0, 36.0, 4.0, 0.0), (62.0, 36.0)),
                   ((1.5, -1.7, 3.3, 82.0, 36.0, 4.0, 0.0), (34.0, 36.0)), lance(pose, LEFT - push, 2.05 - drop * 0.5, -0.6, 10.0, -2.0),
                   lance(pose, LEFT + 0.1 - push, 3.2 - drop * 0.7, -1.3, 4.0, -13.0), lance(pose, LEFT + 0.35 - push, 4.35 - drop, -1.8, 0.0, -21.0))
        return dict(arms=a, irons=b)

    land |= volley(land, 0.0, 0.0)
    push = {**land, "body": (x - 0.62, y, z - 0.24), "pitch": -9.0, "lean": 3.0, "blaze": 1.8}
    push |= volley(push, 0.0, 0.35)
    ease = {**land, "body": (x - 0.45, y, z - 0.15), "pitch": -5.0, "lean": 7.0, "blaze": 1.2, "fire": 1.1, "door": 116.0}
    ease |= volley(ease, -0.55, -0.5)
    back = {**rear, "body": (x - 0.15, y, z - 0.08), "pitch": 1.0, "door": 118.0, "fire": 1.1, "blaze": 1.0, "lids": 0.36, "look": START["look"],
            "near_feet": (shift(nf[0], -0.3, 0, 0.3), *nf[1:]), "far_feet": (shift(ff[0], -0.25, 0, 0.2), *ff[1:])}
    give = dict(body=(x - 0.03, y, z - 0.05), door=114.0)
    give["arms"] = tuple(grip(k, give) for k in range(6))
    take["irons"], give["irons"] = tuple(fires), tuple(angles(in_fire(k, {**START, **give})[1]) for k in range(6))
    p = act(i, [(0, {}), (2, take), (5, rear), (6, {**rear, "pitch": 9.0}), (7, land), (8, push), (9, ease), (11, back), (12, give), (13, {})],
            hold=1 if 2 < i < 12 else 0,
            flame=2 * i / 13 % 1.0, breath=max((i - 6.1) / 5.4, 0.0) if i < 12 else 0.0, blow={7: 1.35, 8: 1.7, 9: 0.9}.get(i, 0.0),
            burst={7: 1.25, 8: 0.95}.get(i, 0.0))
    if i == 12:  # the irons are in the fire, and the arms on their way out again
        p["arms"] = tuple(tuple(a + (b - a) * 0.67 for a, b in zip(*q)) for q in zip(p["arms"], START["arms"]))
    return p


LEFT = -5.95  # where the irons land, to the right of the origin on the sheet


def fall(i):
    """The flames go out, the crown tumbles down, the tongs sink one after the other. What was in the fire runs out over the floor, and the crown lies
    in it."""
    x, y, z = START["body"]
    nf, ff, up = START["near_feet"], START["far_feet"], START["arms"]
    gasp = dict(body=(x + 0.08, y, z + 0.16), pitch=4.0, lean=9.0, door=136.0, stalks=(0.85, 0.85), lids=0.04, brow=-14.0, slip=-0.25, fire=1.4,
                blaze=1.5, jump=0.18,
                arms=tuple(shift(a, 0.0, 0.0, 0.3, 14 if a[3] < 90 else -10, 0, 8) for a in up))
    sag = dict(body=(x - 0.08, y - 0.05, z - 0.2), pitch=-5.0, roll=3.0, lean=5.0, door=122.0, stalks=(0.55, 0.7), lids=0.5, brow=-20.0,
               look=(-14.0, 26.0), fire=0.8, blaze=0.35,
               fold=0.2, tip=14.0, jump=0.0, arms=(shift(up[0], 0.1, 0, 0.6, 20), shift(up[1], 0, 0, -0.3, 16, 0, -6),
                                                   shift(up[2], 0.1, 0, -0.2, 14, 0, -6),
                                                   shift(up[3], 0, 0, 0.3, -16), shift(up[4], -0.2, 0, -0.3, -14, 0, -6),
                                                   shift(up[5], -0.2, 0, -0.2, -12, 0, -6)))
    crash = dict(body=(x + 0.02, y, 0.42), pitch=0.0, roll=0.0, lean=-1.5, door=70.0, stalks=(0.4, 0.5), lids=0.62, brow=-16.0, look=(-10.0, 26.0),
                 fire=0.35, blaze=0.0, fold=0.8,
                 tip=0.0, near_feet=(nf[0], nf[1], shift(nf[2], -0.4, 0.1)), far_feet=(ff[0], ff[1], shift(ff[2], -0.4)))
    flat = ((-1.3, -3.1, -0.12, 0.0, -24.0, 10.0, 78.0), (0.6, -3.1, -0.12, 0.0, -66.0, 9.0, 78.0), (2.2, -2.1, -0.12, 0.0, -80.0, 7.0, 78.0),
            (-3.1, 1.4, -0.12, 0.0, 26.0, 11.0, 78.0), (-2.2, 2.5, -0.12, 0.0, 34.0, 9.0, 78.0), (-1.0, 2.8, 0.9, 12.0, 36.0, 8.0, 40.0))
    crash["arms"] = (shift(flat[0], 0, 0, 0.1, 8, 0, 6, -20), (0.8, -3.05, 0.75, 60.0, -30.0, 12.0, 30.0), (2.2, -1.8, 2.3, 122.0, 38.0, 12.0, 0.0),
                     shift(flat[3], 0, 0, 0.1, 8, 0, 6, -20), (-1.9, 2.4, 0.9, 26.0, 36.0, 12.0, 30.0), (-0.6, 2.5, 2.3, 62.0, 36.0, 12.0, 0.0))
    hop = {**crash, "body": (x + 0.02, y, 0.52), "lean": 2.0, "door": 98.0, "fold": 0.76}
    down = {**crash, "body": (x + 0.02, y, 0.41), "lean": 0.0, "door": 86.0, "fold": 1.0, "arms": flat, "stalks": (0.35, 0.45)}
    # The door stays open, for the melt
    sleep = {**down, "door": 112.0, "stalks": (0.02, 0.25), "lids": 0.95, "brow": -8.0}
    end = {**down, "door": 122.0, "stalks": (0.0, 0.0), "lids": 0.98, "brow": 0.0}
    last = {**START, **gasp}
    loose = []
    for k, (tx, ty, deg) in ((0, (-1.9, -3.5, 8.0)), (3, (-3.9, 0.9, 62.0))):
        cold, d = in_fire(k, last)
        u, a = angles(d)
        mid = (cold + v(tx, ty, 0.0)) / 2
        loose.append(through([(2, (*cold, u, a)), (4, (*mid[:2], 2.5, 262.0, (a + deg) / 2)),
                              (5, (*(0.3 * mid[:2] + 0.7 * v(tx, ty)), 2.1, 308.0, deg)), (6, (tx, ty, 0.5, 350.0, deg)),
                              (7, (tx, ty, 0.5, 366.0, deg)), (8, (tx, ty, 0.12, 360.0, deg)),
                              (15, (tx, ty, 0.12, 360.0, deg))], i))
    # The crown comes off when the house hits the floor, turns over in the air, lands on its rim and settles
    from_ = at(stand({**START, **crash})[1], 0, 0, TOP + 0.2)
    x1, y1, _ = POOL + SHEET[:3, 0] * -1.35 + TOWARD * 0.35
    crown_ = through([(6, (*from_, 0.0, 0.0)), (8, (-2.0, -1.2, 5.0, -120.0, 30.0)), (10, (x1, y1, 1.0, -262.0, 60.0)),
                      (11, (x1, y1, 1.25, -310.0, 70.0)),
                      (12, (x1, y1, 0.55, -338.0, 80.0)), (13, (x1, y1, 0.34, -364.0, 84.0)), (14, (x1, y1, 0.24, -350.0, 86.0)),
                      (15, (x1, y1, 0.2, -347.0, 86.0))], i)
    p = act(i, [(0, {}), (2, gasp), (4, sag), (6, crash), (7, hop), (9, down), (11, sleep), (13, end), (15, end)], hold=0 if i < 3 else 2,
            loose=tuple(loose), off=int(i > 6), crown=crown_,
            heat=float(np.interp(i, [6, 13], [1, 0])), flame=2 * i / 15, rubble=min(max((i - 6) / 7, 0.0), 1.0), melt=min(max((i - 7) / 8, 0.0), 1.0),
            ring=min(max((i - 9.5) / 6.4, 0.0), 1.0),
            steam=[(w, (i - a) / long, size) for w, a, long, size in (("top", 5.5, 5.0, 0.9), ("top2", 6.5, 5.0, 0.6), ("mouth", 10.5, 6.0, 0.5),
                                                            ("left", 5.5, 5.0, 0.6),
                                                                      ("right", 5.5, 5.5, 0.6)) if 0 < (i - a) / long < 1])
    p["fire"] = p["fire"] if i < 8 and i != 6 else 0.1
    return p


STUFFS = {
    **BRICKS,
    "brick": stuff((196, 72, 60), (66, 10, 16), 1.0, 0.42, 0.75),
    "brick2": stuff((164, 52, 52), (56, 8, 16), 1.0, 0.46, 0.75),
    "brick3": stuff((220, 104, 80), (76, 18, 16), 1.0, 0.36, 0.75),
    "soot": stuff((250, 226, 180), (96, 58, 34), 1.0, 0.22, 0.75),  # the white stone; the walls take it where the small ones have soot
    "stone": stuff((250, 226, 180), (96, 58, 34), 1.0, 0.26, 0.9),
    "soot2": stuff((92, 62, 72), (22, 12, 18), 1.0, 0.5, 0.75),
    "mortar": stuff((122, 58, 56), (52, 14, 18), 1.0, 0.2, 0.6),
    "pot": stuff((214, 176, 150), (80, 46, 34), 1.0, 0.4, 0.8),
    "slag": stuff((86, 60, 74), (22, 12, 20), 1.0, 0.4, 0.9),
}

FOES = {"crab_boss": dict(make=cone, clips=dict(idle=idle, hit=hit, strike=strike, fall=fall), room=(84, 16, 19), boss=True, stuffs=STUFFS,
                          hand=["--glow", 1.3], **VIEW)}
