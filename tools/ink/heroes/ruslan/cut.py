"""Cuts one painting of Ruslan into parts.

A part is given as rough corners in the painting's own dots. Between two corners the cut follows the dark line that the painter drew there,
as "intelligent scissors" do, so corners need to be right to a few dots only. `gap` joins two corners with a straight cut instead: use it
off the figure, or where another part covers the edge. Of the parts at one place the front one owns the dot, with the line around it.
"""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from skimage.graph import route_through_array

PAD = 7


def load(path):
    return np.asarray(Image.open(path).convert("RGBA")).astype(np.float32) / 255


def light(px):
    """Brightness as seen on black: what is not there counts as dark, so a cut may run along the outer line."""
    return (px[..., :3] @ np.array([0.30, 0.59, 0.11], np.float32)) * px[..., 3]


def follow(cost, a, b):
    (x0, y0), (x1, y1) = a, b
    h, w = cost.shape
    l, r = max(min(x0, x1) - PAD, 0), min(max(x0, x1) + PAD + 1, w)
    t, d = max(min(y0, y1) - PAD, 0), min(max(y0, y1) + PAD + 1, h)
    path, _ = route_through_array(cost[t:d, l:r], (y0 - t, x0 - l), (y1 - t, x1 - l), fully_connected=True, geometric=True)
    return [(x + l, y + t) for y, x in path]


def settle(cost, p, reach=2):
    """Moves a corner to the darkest dot beside it."""
    x, y = p
    h, w = cost.shape
    l, t = max(x - reach, 0), max(y - reach, 0)
    win = cost[t:min(y + reach + 1, h), l:min(x + reach + 1, w)]
    if win.size == 0:
        return p
    j, i = np.unravel_index(np.argmin(win), win.shape)
    return (l + int(i), t + int(j))


def outline(cost, corners):
    """The closed cut through `corners`. A corner is (x, y), or (x, y, "gap") if the way from it to the next one is straight."""
    pts = [(c[0], c[1]) if len(c) > 2 and c[2] == "gap" else settle(cost, (c[0], c[1])) for c in corners]
    out = []
    for i, c in enumerate(corners):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        out += [a] if len(c) > 2 and c[2] == "gap" else follow(cost, a, b)[:-1]
    return out


def fill(path, shape):
    im = Image.new("L", (shape[1], shape[0]), 0)
    ImageDraw.Draw(im).polygon(path, fill=255, outline=255)
    return np.asarray(im) > 0


def cut(px, parts):
    """`parts`: name -> list of outlines, from back to front. Returns name -> mask of the dots that are seen, and name -> whole outline."""
    lum = light(px)
    solid = nd.gaussian_filter(lum, 0.6)
    cost = 0.02 + np.clip(solid / 0.45, 0, 1) ** 1.5
    there = px[..., 3] > 0.02
    whole, seen = {}, {}
    taken = np.zeros(lum.shape, bool)
    for name in reversed(list(parts)):
        m = np.zeros(lum.shape, bool)
        for corners in parts[name]:
            m |= fill(outline(cost, corners), lum.shape)
        # The line around a part goes with it, as far as it is dark.
        grown = m
        for _ in range(2):
            grown = grown | (nd.binary_dilation(grown) & (solid < 0.16))
        whole[name] = grown & there
        seen[name] = whole[name] & ~taken
        taken |= whole[name]
    left = there & ~taken
    return seen, whole, left
