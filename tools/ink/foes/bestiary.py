"""The machines of the city, awake. Each is built from what the machine is built from: nothing is stuck on.

Every creature has a file of its own with a table `FOES`; here are the parts they share and the list of all of them. Creatures look along
-x; y = -1 is the side toward the viewer. HOWTO.md in the notes and the head of kit.py say how one is built and moved.
"""

from __future__ import annotations

import math

import numpy as np

from kit import TAU, Foe, aim, curve, frames, length, move, scale, turn, unit, v

UPRIGHT = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)  # a sheet's x and y become x and z


# ---------------------------------------------------------------------------------------------------------------------
# Joints and stock parts
# ---------------------------------------------------------------------------------------------------------------------
def turned(f, mat, a, b, profile, segs=20, crease=38.0):
    """A post turned on the lathe from `a` to `b`: `profile` is (radius, 0..1 of the way)."""
    a, b = np.array(a, float), np.array(b, float)
    n = np.linalg.norm(b - a)
    with f.frame(aim(a, b - a)):
        f.lathe(mat, [(r, t * n) for r, t in profile], segs, crease=crease)


def joint(f, at, r, y=1.0, mat="brass", pin="iron"):
    """A round hinge whose pin runs along y."""
    with f.frame(move(*at), turn("x", 90)):
        f.lathe(mat, [(0, -r * 0.7 * y), (r * 0.85, -r * 0.7 * y), (r, -r * 0.5 * y), (r, r * 0.5 * y), (r * 0.85, r * 0.7 * y), (0, r * 0.7 * y)], 20)
        f.lathe(pin, [(0, -r * 0.95 * y), (r * 0.42, -r * 0.95 * y), (r * 0.42, r * 0.95 * y), (0, r * 0.95 * y)], 12)


def spike(f, mat, a, b, r, bend=(0, 0, 0), flat=1.0, up=(0, 1, 0), segs=12, r1=0.01):
    """A tooth or claw from `a` to the point `b`, bowed by `bend`."""
    a, b = np.array(a, float), np.array(b, float)
    f.tube(mat, curve([a, (a + b) / 2 + np.array(bend), b], 12), [r, r * 0.86, r * 0.55, r1], segs, flat=flat, up=up)


def paw(f, hip, knee, foot, r=0.17, mat="iron"):
    """A cast leg with a clawed foot, as good machines have them."""
    hip, knee, foot = v(*hip), v(*knee), v(*foot)
    turned(f, mat, hip, knee, [(r * 1.25, 0), (r * 1.5, 0.3), (r * 0.95, 1)], 16)
    turned(f, mat, knee, foot, [(r * 1.0, 0), (r * 1.1, 0.25), (r * 0.62, 0.72), (r * 0.8, 1)], 16)
    f.ball(mat, knee, r * 1.12, 16)
    f.ball(mat, foot + v(-r * 0.4, 0, r * 0.35), (r * 1.7, r * 1.5, r * 0.95), 18)
    for s in (-1, 0, 1):
        spike(f, "steel", foot + v(-r * 1.6, s * r * 0.95, r * 0.5), foot + v(-r * 3.4, s * r * 1.5, -r * 0.05), r * 0.5, (0, 0, r * 0.5), segs=10)


# File names of the pictures and the module that builds each.
MODULES = {"loom": "loom", "weaver": "weaver", "engine": "engine", "hydra": "engine", "still": "still", "press": "press", "loco": "loco", "lens": "lens",
           "clock_flatbed": "clock", "wraith": "wraith", "wraith_white": "wraith", "wraith_indigo": "wraith",
           "stevedore": "stevedore", "moth": "moth", "mangle": "mangle", "crab": "crab", "mole": "mole", "turner": "turner",
           "dancer": "dancer", "wheel": "wheel", "snail": "snail", "tortoise": "tortoise", "hand": "hand", "cabinet": "cabinet", "quill": "quill", "devil": "devil",
           "elephant": "elephant", "tup": "tup", "drain": "drain", "diver": "diver", "fly": "fly", "arum": "arum", "lamp": "lamp", "shears": "shears",
           "balance": "balance", "bell": "bell", "organ": "organ", "angel": "angel", "ticker": "ticker", "kraken": "kraken"}
# The Hope Brewery.
MODULES |= {name: name for name in "hop grist mash copper wort vat skimmer tun dray cocks corker".split()}
# Variants stand in the module of their body, under its name and their own. A boss has a module of its own.
VARIANTS = {"loom": "carpet iron dobby", "engine": "tide", "still": "glass", "wraith": "worm barley", "diver": "lime bluestone", "moth": "cloth sheet sewn",
            "mangle": "winch steel malt", "mole": "sand earth hops", "dancer": "rove ring sparge", "clock": "enamel dial", "turner": "plate wheel", "wheel": "wood bottle",
            "drain": "gate rings", "fly": "fan", "elephant": "feed ice", "hand": "counter grille bench crowd", "organ": "bellows gilt",
            "angel": "marble effigy", "stevedore": "crane crates sacks", "balance": "gold", "lens": "camera tube globe", "crab": "cone bench kiln lager",
            "tup": "anvil", "bell": "quarters raw", "tortoise": "chest safe gold cask", "kraken": "cable", "ticker": "slug keys",
            "devil": "forme graver", "quill": "double compass excise", "arum": "banana palm stave", "loco": "coach", "press": "yeast"}
MODULES |= {f"{body}_{variant}": body for body, variants in VARIANTS.items() for variant in variants.split()}
MODULES |= {f"{body}_boss": f"{body}_boss" for body in ("wraith", "dancer", "clock", "drain", "elephant", "cabinet", "organ", "angel", "balance", "lens",
                                                       "crab", "tortoise", "kraken", "loco", "press")}


def creature(name):
    """The entry of a creature in the table `FOES` of its module."""
    return __import__(MODULES[name]).FOES[name]
