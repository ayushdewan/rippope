"""The puppet: drawings of a hero cut into layers, a skeleton to pose them with, and helpers to write clips. See HOWTO.md.

All places in a pose are in world units: the hero stands with the middle of the boots at (0, 0), x to the right, y down (so the head
is at about y = -300), and one unit is one dot of a 260x320 idle frame. Places in a painting are in its own dots.
"""
import copy
import math
from dataclasses import dataclass, field

# World units for every dot of a painting, as tools/build_sprites.py scales them.
UNIT = 0.3057199

# What every joint hangs on. Feet stand by themselves. "l" and "r" are the left and right of the picture, not of the hero.
PARENT = {
    "hips": None, "chest": "hips", "neck": "chest", "head": "neck",
    "sh_l": "chest", "el_l": "sh_l", "ha_l": "el_l", "sh_r": "chest", "el_r": "sh_r", "ha_r": "el_r",
    "hip_l": "hips", "hip_r": "hips", "an_l": None, "an_r": None, "to_l": "an_l", "to_r": "an_r", "kn_l": "hip_l", "kn_r": "hip_r",
}
TORSO = ["hips-chest", "chest-neck", "neck-head", "chest-sh_l", "chest-sh_r"]
ARM_L, ARM_R = ["sh_l-el_l", "el_l-ha_l"], ["sh_r-el_r", "el_r-ha_r"]
LEGS = ["hips-hip_l", "hips-hip_r", "hip_l-kn_l", "kn_l-an_l", "an_l-to_l", "hip_r-kn_r", "kn_r-an_r", "an_r-to_r"]
BODY = TORSO + ARM_L + ARM_R + LEGS


@dataclass
class Layer:
    """One part of a drawing. `area` is a list of outlines in dots of the painting, and None is whatever the layers before it leave.
    With `picture`, a file in the hero's folder as large as the painting, the part is that picture, and nothing is cut.
    `bones` are what bends it: "a-b" for a bone between two joints, or a single joint. `under` are outlines where the part goes on
    beneath the layers in front although nothing shows it. A `spare` part, such as another head, is only drawn when a pose swaps it in.
    `detail` are outlines within which small marks are kept as painted. `ink` are options of the hand for this part alone."""
    name: str
    area: list = None
    bones: list = field(default_factory=lambda: list(BODY))
    picture: str = None
    spare: bool = False
    under: list = field(default_factory=list)
    detail: list = field(default_factory=list)
    ink: dict = field(default_factory=dict)


class Drawing:
    """A painting that is inked and cut: `layers` from front to back. `foot` is the place in the painting that stands at (0, 0)."""

    def __init__(self, name, source, foot, joints, layers, size=1.0, parent=None, ink=None):
        self.name, self.source, self.foot, self.size = name, source, foot, size
        self.unit = UNIT * size
        self.joints, self.layers, self.ink = joints, layers, ink or {}
        self.parent = {**PARENT, **(parent or {})}
        for j in joints:
            self.parent.setdefault(j, None)
        for layer in layers:
            for bone in layer.bones:
                for j in bone.split("-"):
                    if j not in joints:
                        raise SystemExit(f"{name}, layer {layer.name}: there is no joint {j}")

    def world(self, p):
        return ((p[0] - self.foot[0]) * self.unit, (p[1] - self.foot[1]) * self.unit)

    def pose(self):
        return Pose(self, {j: self.world(p) for j, p in self.joints.items()})


class Pose:
    """Where every joint of one drawing is. The methods change it and return it, so they can be written one after another."""

    def __init__(self, drawing, at):
        self.drawing, self.at = drawing, dict(at)
        self.solid, self.only = {}, None
        self.hidden = {layer.name for layer in drawing.layers if layer.spare}

    def copy(self):
        out = copy.copy(self)
        out.at, out.solid, out.hidden = dict(self.at), dict(self.solid), set(self.hidden)
        return out

    def rest(self, joint):
        return self.drawing.world(self.drawing.joints[joint])

    def hangs(self, joint):
        """The joint and everything that hangs on it."""
        out, parent = [], self.drawing.parent
        for j in self.at:
            k = j
            while k is not None and k != joint:
                k = parent.get(k)
            if k == joint:
                out.append(j)
        return out

    def shift(self, joint, dx, dy=0.0, alone=False):
        """Moves a joint and what hangs on it."""
        for j in [joint] if alone else self.hangs(joint):
            x, y = self.at[j]
            self.at[j] = (x + dx, y + dy)
        return self

    def turn(self, joint, degrees, about=None):
        """Turns a joint and what hangs on it, clockwise, about the joint it hangs on or about another."""
        cx, cy = self.at[about or self.drawing.parent[joint]]
        c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
        for j in self.hangs(joint):
            x, y = self.at[j][0] - cx, self.at[j][1] - cy
            self.at[j] = (cx + x * c - y * s, cy + x * s + y * c)
        return self

    def reach(self, joint, x, y, follow=1.0):
        """Puts a hand or a foot at a place and bends the limb to it. What hangs on it turns with the last bone by `follow`."""
        mid = "kn_" + joint[-1] if joint.startswith("an_") else self.drawing.parent[joint]
        top = self.drawing.parent[mid]
        rest = {j: self.rest(j) for j in (top, mid, joint)}
        a, b = math.dist(rest[top], rest[mid]), math.dist(rest[mid], rest[joint])
        before = math.atan2(self.at[joint][1] - self.at[mid][1], self.at[joint][0] - self.at[mid][0])
        old = self.at[joint]
        # The limb keeps bending to the side it bends to in the painting.
        r = rest
        bend = (r[mid][0] - r[top][0]) * (r[joint][1] - r[top][1]) - (r[mid][1] - r[top][1]) * (r[joint][0] - r[top][0])
        self.at[mid] = _elbow(self.at[top], (x, y), a, b, 1 if bend > 0 else -1)
        angle = math.atan2(y - self.at[mid][1], x - self.at[mid][0]) - before
        c, s = math.cos(angle * follow), math.sin(angle * follow)
        for j in self.hangs(joint):
            ox, oy = self.at[j][0] - old[0], self.at[j][1] - old[1]
            self.at[j] = (x + ox * c - oy * s, y + ox * s + oy * c)
        return self

    def plant(self):
        """Bends the knees so that the feet stay where they are. Done for every frame by itself."""
        for s in "lr":
            if f"an_{s}" in self.at and f"kn_{s}" in self.at:
                self.reach(f"an_{s}", *self.at[f"an_{s}"], follow=0.0)
        return self

    def stretch(self, sx, sy, about=(0.0, 0.0)):
        """Squashes or stretches the whole figure about a place, the ground by default. Feet stay."""
        for j, (x, y) in self.at.items():
            if j[:3] not in ("an_", "to_"):
                self.at[j] = (about[0] + (x - about[0]) * sx, about[1] + (y - about[1]) * sy)
        return self

    def fade(self, layer, solid):
        """How much of a layer is seen, 0 to 1."""
        self.solid[layer] = solid
        return self

    def hide(self, *layers):
        self.hidden |= set(layers)
        return self

    def swap(self, layer, spare):
        """Draws a spare part instead of another, such as the laughing head."""
        self.hidden.add(layer)
        self.hidden.discard(spare)
        return self

    def show(self, *layers):
        """Draws only these layers, for a part that is borrowed by a figure drawn from another painting."""
        self.only = set(layers)
        self.hidden -= self.only
        return self


def _elbow(top, end, a, b, side):
    dx, dy = end[0] - top[0], end[1] - top[1]
    d = max(math.hypot(dx, dy), 1e-6)
    if d >= a + b:
        return (top[0] + dx * a / (a + b), top[1] + dy * a / (a + b))
    d2 = max(d, abs(a - b) + 1e-6)
    along = (a * a - b * b + d2 * d2) / (2 * d2)
    high = math.sqrt(max(a * a - along * along, 0.0)) * side
    return (top[0] + dx / d * along + dy / d * high, top[1] + dy / d * along - dx / d * high)


def between(a, b, u):
    """Pose `a` on its way to `b`, `u` from 0 to 1, still drawn with the drawing of `a`. Bones turn and change length, so arms do not shrink on
    the way. Joints that `b` does not have go along with what they hang on."""
    out = a.copy()
    parent = a.drawing.parent
    done = {}

    def place(j):
        if j in done:
            return done[j]
        p = parent.get(j)
        if j not in b.at:
            base = place(p) if p else (0.0, 0.0)
            old = a.at[p] if p else (0.0, 0.0)
            done[j] = (base[0] + a.at[j][0] - old[0], base[1] + a.at[j][1] - old[1])
        elif p is None or p not in a.at or p not in b.at:
            done[j] = tuple(x + (y - x) * u for x, y in zip(a.at[j], b.at[j]))
        else:
            base = place(p)
            va = (a.at[j][0] - a.at[p][0], a.at[j][1] - a.at[p][1])
            vb = (b.at[j][0] - b.at[p][0], b.at[j][1] - b.at[p][1])
            ga, gb = math.atan2(va[1], va[0]), math.atan2(vb[1], vb[0])
            turn = (gb - ga + math.pi) % (2 * math.pi) - math.pi
            size = math.hypot(*va) * (1 - u) + math.hypot(*vb) * u
            done[j] = (base[0] + size * math.cos(ga + turn * u), base[1] + size * math.sin(ga + turn * u))
        return done[j]

    for j in a.at:
        out.at[j] = place(j)
    return out


def trail(poses, chains, stiff=60.0, damp=9.0, seconds=0.048, loop=False, share=1.0):
    """Lets the ends of cloth, hair and straps lag behind and swing after the body. `poses` are the frames of a clip in order, `chains` lists of
    joints from the root outward. A soft spring pulls every joint to where the pose has it. Low `stiff` lags more, low `damp` swings longer.
    With `loop` the swing of the end runs into the beginning."""
    for chain in chains:
        speed, at, late = {}, {}, []
        rounds = 4 if loop else 1
        for turn in range(rounds):
            for pose in poses:
                drag, now = (0.0, 0.0), {}
                for j in chain:
                    if j not in pose.at:
                        continue
                    goal = (pose.at[j][0] + drag[0], pose.at[j][1] + drag[1])
                    if j not in at:
                        at[j], speed[j] = goal, (0.0, 0.0)
                    dt = seconds / 8
                    for _ in range(8):
                        ax = (goal[0] - at[j][0]) * stiff - speed[j][0] * damp
                        ay = (goal[1] - at[j][1]) * stiff - speed[j][1] * damp
                        speed[j] = (speed[j][0] + ax * dt, speed[j][1] + ay * dt)
                        at[j] = (at[j][0] + speed[j][0] * dt, at[j][1] + speed[j][1] * dt)
                    drag = (at[j][0] - pose.at[j][0], at[j][1] - pose.at[j][1])
                    now[j] = (pose.at[j][0] + drag[0] * share, pose.at[j][1] + drag[1] * share)
                if turn == rounds - 1:
                    late.append(now)
        for pose, now in zip(poses, late):
            pose.at.update(now)
    return poses


@dataclass
class Smear:
    """A stroke of a dry brush, for a weapon too fast to be seen: `pts` are (x, y, width) in world units, `color` is sRGB."""
    pts: list
    color: tuple = (239, 231, 212)
    strong: float = 0.8


def arc(cx, cy, r, a0, a1, wide, n=14, thin=0.0):
    """The points of a swing about (cx, cy) from one angle to another, in degrees, 0 to the right and 90 down, thin at the beginning."""
    out = []
    for i in range(n + 1):
        u = i / n
        a = math.radians(a0 + (a1 - a0) * u)
        out.append((cx + r * math.cos(a), cy + r * math.sin(a), max(wide * (thin + (1 - thin) * u ** 0.8) * min(1.0, (1 - u) * 6 + 0.25), 0.15)))
    return out


class Frame:
    """What one frame shows, from back to front: poses and smears."""

    def __init__(self, *things):
        self.things = list(things)


# Timing -------------------------------------------------------------------------------------------------------------------------------------

def soft(u):
    """Slow at both ends."""
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def quick(u):
    """Fast at first, then settling."""
    return 1 - (1 - min(max(u, 0.0), 1.0)) ** 3


def gather(u):
    """Slow at first, then fast."""
    return min(max(u, 0.0), 1.0) ** 3


def over(u, much=1.7):
    """Shoots past the end and comes back."""
    u = min(max(u, 0.0), 1.0) - 1
    return u * u * ((much + 1) * u + much) + 1


def track(t, *keys):
    """A number over time: `keys` are (time, value) or (time, value, ease), the ease being how it gets there. Before the first key and after the last
    it stands still."""
    if t <= keys[0][0]:
        return keys[0][1]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            ease = b[2] if len(b) > 2 else soft
            return a[1] + (b[1] - a[1]) * ease((t - a[0]) / (b[0] - a[0]))
    return keys[-1][1]


def wave(t, turns=1, late=0.0):
    """-1 to 1 and back, `turns` whole times while t goes from 0 to 1, so that a loop closes."""
    return math.sin((t * turns - late) * 2 * math.pi)
