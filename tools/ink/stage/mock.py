"""Puts a hall together as the game does, with stand-in figures, to judge it by. The numbers come from app/rippope/run/arena.blood."""
import pathlib

import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[3]
W, H = 344, 268
FLOOR_Y, HERO_X, FOE_X, FOE_Y = 252.0, 98.0, 250.0, 175.0
HERO_TALL, FOE_SIDE = 226.0, 160.0
TORCH_X, TORCH_Y = 22.81, 141.0
LAMP = (0xF0, 0xA0, 0x50)


def sprite(name):
    """A shipped figure; those files are bare RGBA dots."""
    path = ROOT / "resources" / "sprites" / f"{name}.rgba"
    b = path.read_bytes()
    size = (260, 320) if len(b) == 260 * 320 * 4 else (288, 288)
    return Image.frombytes("RGBA", size, b)


class Scene:
    def __init__(self, hall, dots=2.0):
        """`dots` is how many there are to a point: 2 on the screens the game is made for."""
        self.k = dots
        self.a = np.asarray(hall.convert("RGB").resize((round(W * dots), round(H * dots)), Image.LANCZOS), float)
        y, x = np.mgrid[0:self.a.shape[0], 0:self.a.shape[1]]
        self.x, self.y = (x + 0.5) / dots, (y + 0.5) / dots

    def glow(self, x, y, r, color, strength):
        t = np.clip(np.hypot(self.x - x, self.y - y) / r, 0, 1)
        self.a = np.minimum(self.a + (strength * (1 - t * t) * (1 - t) ** 2)[..., None] * np.array(color, float), 255)

    def dim(self, alpha, color=(5, 7, 12)):
        self.a = self.a * (1 - alpha[..., None]) + np.array(color, float) * alpha[..., None]

    def shadow(self, x, y, size):
        self.dim(0.55 * np.clip(1 - (np.abs(self.x - x) / (size * 36 * 1.0) + np.abs(self.y - y) / (size * 18 * 1.0)) / 2, 0, 1))

    def put(self, image, x, y, w, h):
        k = self.k
        x0, y0, x1, y1 = round(x * k), round(y * k), round((x + w) * k), round((y + h) * k)
        p = np.asarray(image.convert("RGBA").resize((x1 - x0, y1 - y0), Image.LANCZOS), float)
        ax, ay, bx, by = max(x0, 0), max(y0, 0), min(x1, self.a.shape[1]), min(y1, self.a.shape[0])
        p = p[ay - y0:by - y0, ax - x0:bx - x0]
        a = p[..., 3:] / 255
        self.a[ay:by, ax:bx] = self.a[ay:by, ax:bx] * (1 - a) + p[..., :3] * a

    def flame(self, image, x, foot, height=38.0):
        k = height / 40.0
        self.put(image, x - 18 * k, foot - 46 * k, 36 * k, 48 * k)

    def chest(self, image, grand, x, foot, k=1.38):
        w, h = (86.0, 89.6) if grand else (70.0, 80.8)
        self.put(image, x - w * 0.5 * k, foot - (h - 6.0) * k, w * k, h * k)

    def recess(self, deep=24.0):
        def ramp(d, share):
            t = np.clip(d / (deep * share), 0, 1)
            return np.where(t < 0.35, 0.86 + (0.30 - 0.86) * t / 0.35, 0.30 * (1 - (t - 0.35) / 0.65))
        for d, share in ((self.y, 1.0), (self.x, 0.7), (W - self.x, 0.7), (H - self.y, 0.45)):
            self.dim(ramp(d, share), (5, 3, 10))

    def image(self):
        return Image.fromarray(np.clip(self.a + 0.5, 0, 255).astype("uint8"))


def staged(hall, flames, dots=2.0, hero="perry_tier1_idle", foe="foe_beetle", chest=None, fight=False, hero_image=None, foe_image=None):
    """The hall with everything the game puts in front of it at rest. `flames` are two frames of the fire, left and right."""
    s = Scene(hall, dots)
    s.glow(TORCH_X, TORCH_Y - 12, 116, LAMP, 0.20)
    s.glow(W - TORCH_X, TORCH_Y - 12, 116, LAMP, 0.20)
    if hero:
        s.shadow(HERO_X, FLOOR_Y - 3, 1.12)
    if foe:
        s.shadow(FOE_X, FLOOR_Y - 2, FOE_SIDE * 0.0066)
        s.glow(FOE_X, FOE_Y, FOE_SIDE * 0.62, (150, 90, 200), 0.34)
    elif chest:
        s.glow(FOE_X, FLOOR_Y - 32, 96, (0xE0, 0xB0, 0x50), 0.14)
    for x, f in ((TORCH_X, flames[0]), (W - TORCH_X, flames[1])):
        s.flame(f, x, TORCH_Y)
    if chest and not foe:
        s.chest(chest[0], chest[1], FOE_X, FLOOR_Y + 1)
    if foe:
        g = foe_image or sprite(foe)
        side = FOE_SIDE
        s.put(g, FOE_X - side / 2, FLOOR_Y - side * (1 - 4 / 288), side, side)
    if hero:
        g = hero_image or sprite(hero)
        tall = HERO_TALL * 320 / 316
        s.put(g, HERO_X - tall * g.width / g.height / 2, FLOOR_Y - HERO_TALL, tall * g.width / g.height, tall)
    s.recess()
    if fight:
        s.dim(np.where((s.y > 2) & (s.y < 40), 0.58, 0.0), (18, 16, 24))
        s.dim(np.where((s.y > 25) & (s.y < 35) & (s.x > 12) & (s.x < W - 12), 0.9, 0.0), (150, 40, 50))
    return s.image()
