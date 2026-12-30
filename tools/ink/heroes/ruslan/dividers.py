"""The head of Ruslan's staff, brass dividers around a burning core, painted from a small model, so that it can turn about the staff, open and
close, and burn up or go out. It is painted in the manner of the pictures and where tier1_idle.png has it, and is inked like everything else.

Places in the model: u along the staff (0 at the hub under the core), v across it in the plane of the dividers, w out of that plane.
"""
import numpy as np
from PIL import Image
from scipy import ndimage as nd

HUB, TIP = np.array([537.0, 197.0]), np.array([561.0, 20.0])
UP = (TIP - HUB) / np.hypot(*(TIP - HUB))
SIDE = np.array([-UP[1], UP[0]])
CORE, HINGE, KNOB, LEG = 50.0, 135.0, 178.0, 194.0
FINE = 2
BRASS, COPPER, IRON, FIRE = 0, 1, 2, 3
SKIN = np.array([[0.90, 0.64, 0.24], [0.68, 0.46, 0.31], [0.36, 0.25, 0.22], [0.93, 0.32, 0.07]], np.float32)
SHADE = np.array([[0.42, 0.25, 0.10], [0.36, 0.22, 0.16], [0.17, 0.11, 0.10], [0.55, 0.10, 0.03]], np.float32)
SHINE = np.array([[1.0, 0.84, 0.42], [0.98, 0.74, 0.40], [0.78, 0.55, 0.40], [1.0, 0.86, 0.35]], np.float32)
LINE = np.array([0.055, 0.035, 0.035], np.float32)


def box(p, half):
    q = np.abs(p) - half
    return np.sqrt((np.maximum(q, 0) ** 2).sum(-1)) + np.minimum(q.max(-1), 0)


def rod(across, along, r, half):
    d0, d1 = across - r, np.abs(along) - half
    return np.minimum(np.maximum(d0, d1), 0) + np.hypot(np.maximum(d0, 0), np.maximum(d1, 0))


def solids(p, opened):
    """Distance to every piece, and what it is made of."""
    u, v, w = p[..., 0], p[..., 1], p[..., 2]
    out = []
    ball = lambda at, r: np.sqrt((u - at) ** 2 + v ** 2 + w ** 2) - r  # noqa: E731
    out.append((ball(KNOB, 10.5), BRASS))
    out.append((rod(np.hypot(v, w), u - 159, 7.5 + (KNOB - 12 - u) * 0.12, 12), COPPER))
    disc = lambda at, r, deep: rod(np.hypot(u - at, v), w, r, deep) - 1.0  # noqa: E731
    out.append((disc(HINGE, 17, 9), BRASS))
    out.append((disc(HINGE, 8.5, 12.5), COPPER))
    for s in (-1, 1):
        a = np.radians(opened)
        x, y = -(u - HINGE), v
        along, off = x * np.cos(a) + s * y * np.sin(a), -x * np.sin(a) * s + y * np.cos(a)
        wide = np.clip(11.5 * np.clip((LEG - along) / 118, 0.06, 1), 0.8, 11.5)
        q = np.stack([along - LEG / 2 + 4, off * 11.5 / wide, (w - 3.0 * s) * 5.5 / np.clip(wide * 0.6, 1.2, 5.5)], -1)
        out.append((box(q, np.array([LEG / 2 + 4, 9.0, 3.4], np.float32)) * np.clip(wide / 11.5, 0.25, 1) - 1.9, COPPER))
    out.append((rod(np.hypot(v, w), u - 103, 6.0 + 2.5 * np.exp(-((u - 108) / 5.0) ** 2) + 2.0 * np.exp(-((u - 88) / 6.0) ** 2), 26), IRON))
    out.append((ball(CORE, 24.5), FIRE))
    out.append((rod(np.hypot(v, w), u - 20, 8.5, 6), COPPER))
    out.append((disc(0, 16, 10), BRASS))
    out.append((disc(0, 8, 13.5), COPPER))
    out.append((rod(np.hypot(v, w), u + 20, 10.5 + 2.0 * np.exp(-((u + 14) / 4.0) ** 2), 16), BRASS))
    # The graduated arc, open at the top. Half a turn brings everything back to where it was.
    r, turn = np.hypot(u - 55, v), np.degrees(np.arctan2(v, u - 55))
    rim = np.maximum(np.abs(r - 58.5) - 6.0, np.abs(w) - 4.0)
    out.append((np.where(np.abs(turn) < 52, 40.0, np.maximum(rim, 0) * 0.9 + np.minimum(rim, 0)), BRASS))
    return out


def noise(shape, scale, seed):
    small = np.random.default_rng(seed).random((max(shape[0] // scale, 2) + 2, max(shape[1] // scale, 2) + 2)).astype(np.float32)
    return np.asarray(Image.fromarray(small).resize((shape[1], shape[0]), Image.BICUBIC))


def ring(at, r, lean, phase, n=720):
    """A tilted orbit around the core: places, and how brightly each burns, with a bright spot that runs around."""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    x, z = r * np.cos(t), r * np.sin(t)
    y = at + z * np.sin(lean) + x * 0.10
    head = ((t / (2 * np.pi) - phase) % 1.0)
    return np.stack([y, x, z * np.cos(lean)], -1), 0.25 + 0.75 * head ** 2.2


def paint(turned=0.0, opened=23.5, fire=1.0, phase=0.0, orbits=1.0, size=(688, 1024)):
    """The head as an RGBA picture as large as the painting. Angles in degrees, fire 0 to 1.3, phase 0 to 1 for the orbits."""
    x0, y0, w, h = 398, 0, 290, 262
    gx, gy = np.meshgrid((np.arange(w * FINE) + 0.5) / FINE + x0, (np.arange(h * FINE) + 0.5) / FINE + y0)
    d = np.stack([gx - HUB[0], gy - HUB[1]], -1)
    u, side = (d @ UP).astype(np.float32), (d @ SIDE).astype(np.float32)
    c, s = np.cos(np.radians(turned)), np.sin(np.radians(turned))
    # A little from above, so that discs and arc keep some depth.
    live = (np.abs(side) < 130) & (u > -40)
    U, S = u[live], side[live]
    depth = np.full(U.shape, 95.0, np.float32)

    def model(z):
        return np.stack([U, S * c + z * s, -S * s + z * c], -1)

    busy = np.arange(len(U))
    for _ in range(60):
        z = depth[busy]
        here = np.stack([U[busy], S[busy] * c + z * s, -S[busy] * s + z * c], -1)
        dist = np.min([k for k, _ in solids(here, opened)], 0)
        depth[busy] = z - np.clip(dist, 0.02, 40) * 0.92
        busy = busy[(dist > 0.12) & (depth[busy] > -95)]
        if not len(busy):
            break
    got = solids(model(depth), opened)
    dist = np.stack([k for k, _ in got])
    piece = dist.argmin(0)
    hit = dist.min(0) < 0.9
    made = np.array([m for _, m in got])[piece]
    f = lambda q: np.min([k for k, _ in solids(q, opened)], 0)  # noqa: E731
    p, e = model(depth), 0.7
    grad = np.zeros_like(p)
    near = np.flatnonzero(hit)
    for i, step in enumerate(np.eye(3, dtype=np.float32) * e):
        grad[near, i] = f(p[near] + step) - f(p[near] - step)
    grad /= np.maximum(np.linalg.norm(grad, axis=-1, keepdims=True), 1e-5)
    # Back to the picture: right, down, toward the eye.
    nu, ns, nz = grad[:, 0], grad[:, 1] * c - grad[:, 2] * s, grad[:, 1] * s + grad[:, 2] * c
    nx, ny = nu * UP[0] + ns * SIDE[0], nu * UP[1] + ns * SIDE[1]
    lit = -0.72 * nx - 0.50 * ny + 0.48 * nz
    size2 = live.shape

    def full(v, fill=0.0):
        out = np.full(size2, fill, np.float32)
        out[live] = v
        return out

    lit, mask, zed, which, made = full(lit), full(hit) > 0, full(np.where(hit, depth, -200), -200), full(np.where(hit, piece, -1), -1), full(made).astype(int)
    grain = noise(size2, 9, 5) * 0.6 + noise(size2, 26, 9) * 0.4
    k = np.clip((lit + (grain - 0.5) * 0.35 - 0.02) / 0.62, 0, 1)[..., None]
    rgb = SHADE[made] * (1 - k) + SKIN[made] * k
    glint = np.clip((lit - 0.70) / 0.14, 0, 1)[..., None]
    rgb = rgb * (1 - glint * 0.9) + SHINE[made] * glint * 0.9
    # The marks on the arc.
    um, vm = u - 55, side / (c if abs(c) > 0.3 else 0.3)
    ticks = (np.abs((np.degrees(np.arctan2(vm, um)) / 11.0) % 1.0 - 0.5) < 0.09) & (which == len(got) - 1) & (abs(c) > 0.45)
    rgb[ticks] = rgb[ticks] * 0.35
    # The core: coal at the rim, white where it burns.
    burn = made == FIRE
    q = np.hypot(u - CORE, side) / 24.5
    veins = noise(size2, 13, int(phase * 40) % 7 + 20) * 0.6 + noise(size2, 30, 31) * 0.4
    heat = np.clip((1.25 - q * 0.95) * (0.55 + veins * 0.9), 0, 1.4) * fire
    ramp = np.array([[0.13, 0.07, 0.07], [0.45, 0.11, 0.05], [0.90, 0.30, 0.05], [1.0, 0.66, 0.15], [1.0, 0.95, 0.70]], np.float32)
    at = np.clip(heat, 0, 1.2) / 1.2 * 3.999
    i = at.astype(int)
    hot = ramp[i] * (1 - (at - i))[..., None] + ramp[np.minimum(i + 1, 4)] * (at - i)[..., None]
    rgb = np.where((burn & mask)[..., None], hot, rgb)
    # Fire light on the brass around it.
    near = np.exp(-(np.maximum(np.hypot(u - CORE, side) - 24, 0) / 26.0) ** 2) * fire * 0.45 * (~burn)
    rgb = rgb * (1 - near[..., None]) + np.array([1.0, 0.45, 0.12], np.float32) * near[..., None]
    # Contours: between pieces, and where one lies well in front of another.
    solid = nd.binary_closing(mask, iterations=1)
    edge = np.zeros(size2, bool)
    for ax in (0, 1):
        a, b = zed, np.roll(zed, 1, ax)
        jump = (np.abs(a - b) > 6.0) | (which != np.roll(which, 1, ax))
        edge |= jump
    thick = nd.distance_transform_edt(~edge) / FINE
    inside = np.clip(1.9 - thick, 0, 1)[..., None]
    rgb = rgb * (1 - inside) + LINE * inside
    out = nd.distance_transform_edt(~solid) / FINE
    rim = np.clip(2.6 - out, 0, 1)
    a = np.where(solid, 1.0, rim)
    rgb = np.where(solid[..., None], rgb, LINE)
    px = np.dstack([rgb * a[..., None], a]).astype(np.float32)

    # Fire in the air: the glow behind the brass, and the orbits in front of and behind it.
    air = np.zeros((*size2, 4), np.float32)
    r = np.hypot(u - CORE, side)
    halo = np.clip(np.exp(-(r / 46.0) ** 2) * 0.42 * fire, 0, 0.6)
    if fire > 0.02:
        air = np.dstack([np.array([1.0, 0.55, 0.18], np.float32) * halo[..., None], halo]).astype(np.float32)
        px = px + air * (1 - px[..., 3:])
    if orbits * fire > 0.02:
        for at_u, radius, lean, late in ((CORE + 2, 82, 0.36, 0.0), (HINGE - 2, 40, 0.42, 0.45)):
            pts, strong = ring(at_u, radius, lean, (phase + late) % 1.0)
            # The orbits do not turn with the brass.
            sx, z = pts[:, 1], pts[:, 2]
            X = HUB[0] + pts[:, 0] * UP[0] + sx * SIDE[0]
            Y = HUB[1] + pts[:, 0] * UP[1] + sx * SIDE[1]
            ix, iy = ((X - x0) * FINE).astype(int), ((Y - y0) * FINE).astype(int)
            ok = (ix >= 0) & (iy >= 0) & (ix < w * FINE) & (iy < h * FINE)
            ok[ok] &= zed[iy[ok], ix[ok]] < z[ok] + 2
            dots = np.zeros(size2, np.float32)
            np.maximum.at(dots, (iy[ok], ix[ok]), strong[ok])
            body = nd.gaussian_filter(nd.maximum_filter(dots, footprint=np.hypot(*np.mgrid[-4:5, -4:5]) <= 1.15 * FINE), 0.35 * FINE)
            soft = nd.gaussian_filter(body, 1.5 * FINE) * 1.1
            power = np.clip(orbits * fire, 0, 1.2)
            for m, col in ((soft, (1.0, 0.36, 0.06)), (body, (1.0, 0.66, 0.16))):
                m = np.clip(m * power, 0, 1)[..., None]
                px = np.dstack([np.array(col, np.float32) * m, m]) + px * (1 - m)
    small = px.reshape(h, FINE, w, FINE, 4).mean((1, 3))
    a = small[..., 3:]
    out = np.zeros((size[1], size[0], 4), np.float32)
    out[y0:y0 + h, x0:x0 + w] = np.dstack([small[..., :3] / np.maximum(a, 1e-4), a])
    return Image.fromarray((np.clip(out, 0, 1) * 255).round().astype("uint8"), "RGBA")
