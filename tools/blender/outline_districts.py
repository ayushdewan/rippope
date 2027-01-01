"""Traces what the city's picture shows of each London district and of the duelling amphitheatre, for the app to outline the
one under the pointer.

    Blender -b resources/3d/victorian_london.blend --factory-startup -P tools/blender/outline_districts.py [-- --preview out.png --seen seen.npy]

Run it after `render_london.py`. It looks through the picture's own camera at every point of a 1600x1000 grid and notes whose
building is seen there, so a district ends where something stands in front of it. The scene is not saved. Writes
`app/rippope/map/london_outlines.blood`.
"""
import pathlib
import sys

import bpy
import numpy as np
from mathutils import Vector

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/blender"))
import london_coords as lc  # noqa: E402

W, H = lc.RES_X, lc.RES_Y
OWNERS = [
    ("RH_Mini_", [0]), ("CM_Mills_", [1]), ("LDN_Shutterglass_", [2]), ("CM_BigBen_", [3]), ("LDN_Railworks_", [4]),
    ("Cons_", [5]), ("Vaults_", [6]), ("ObsMint_", [7, 8]), ("LDN_Press_", [9]), ("LDN_Telegraph_", [10]),
    ("LDN_FA_Foundry_", [11]), ("LDN_FA_Citadel_", [12]), ("Arena_", [15]), ("ArenaFine_", [15]),
]
ARENA = 15       # no district, but outlined like one; `ARENA_OUTLINE` in `app/rippope/map/amphitheatre.blood`
CLOSE = 7        # gaps up to about twice this many pixels are closed
CLOSE_MORE = {4: 13, 10: 17}   # the station's forecourt behind the Mint's chimneys, the telegraph's lattice mast
SMOOTH = 3       # spikes and corners smaller than this go
SPIKES = {10}    # the telegraph keeps the tip of its mast
SLACK = 1.5      # how far a simplified outline may stray, in pixels


def works_places():
    """Where the buildings of the Hope Brewery and the Loving Cup Pottery stand: west, east, south and north of them. They are part of
    the city's fabric, whose objects each hold one material of the whole city, so what is seen there is told apart by its place."""
    from london.city_fabric import QUARTERS
    out = {}
    for name, chapter in (("brewery", lc.BREWERY), ("pottery", lc.POTTERY)):
        _, west, south, wide, deep = next(q for q in QUARTERS if q[0].__name__ == name)
        out[chapter] = west, west + wide, south + deep - 1.40, south + deep + 0.05  # the yard before the kilns is left out
    return out


def look():
    """Which district is seen at each pixel; -1 for none."""
    for name in ("NoInk", lc.COLL_RIG):
        bpy.data.collections[name].hide_viewport = True
    for o in bpy.data.objects:
        if "smoke" in o.name or "steam" in o.name:
            o.hide_viewport = True
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    scene = bpy.context.scene
    owner = {}
    for o in bpy.data.objects:
        for prefix, chapters in OWNERS:
            if o.name.startswith(prefix):
                owner[o.name] = chapters

    places = works_places()

    cam = bpy.data.objects["LDN_EngravingCam"]
    eye = cam.matrix_world.translation.copy()
    turn = cam.matrix_world.to_3x3()
    half_w = cam.data.sensor_width * 0.5 / cam.data.lens
    half_h = half_w * H / W
    seen = np.full((H, W), -1, dtype=np.int16)
    for py in range(H):
        y = (1.0 - 2.0 * (py + 0.5) / H) * half_h
        for px in range(W):
            x = (2.0 * (px + 0.5) / W - 1.0) * half_w
            hit, at, _, _, obj, _ = scene.ray_cast(deps, eye, turn @ Vector((x, y, -1.0)))
            if hit and obj.name in owner:
                chapters = owner[obj.name]
                seen[py, px] = chapters[0] if len(chapters) == 1 else min(chapters, key=lambda c: (at.x - lc.DISTRICTS[c].x) ** 2 + (at.y - lc.DISTRICTS[c].y) ** 2)
            elif hit and obj.name.startswith("Fab_") and at.z > lc.GROUND_Z + 0.03:
                for chapter, (west, east, south, north) in places.items():
                    if west < at.x < east and south < at.y < north:
                        seen[py, px] = chapter
    return seen


def spread(mask, r):
    """`mask` grown by a disc of radius `r`."""
    out = np.zeros_like(mask)
    for dy in range(-r, r + 1):
        dx = int((r * r - dy * dy) ** 0.5)
        row = np.zeros_like(mask)
        a, b = max(0, -dy), H - max(0, dy)
        row[a + dy:b + dy] = mask[a:b]
        sums = np.cumsum(np.pad(row.astype(np.int32), ((0, 0), (dx + 1, dx))), axis=1)
        out |= (sums[:, 2 * dx + 1:] - sums[:, :W]) > 0
    return out


def pieces(mask):
    """The connected pieces of `mask`, the largest first."""
    left, out = mask.copy(), []
    while left.any():
        y, x = np.argwhere(left)[0]
        piece, todo = np.zeros_like(mask), [(int(y), int(x))]
        left[y, x] = False
        while todo:
            y, x = todo.pop()
            piece[y, x] = True
            for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= ny < H and 0 <= nx < W and left[ny, nx]:
                    left[ny, nx] = False
                    todo.append((ny, nx))
        out.append(piece)
    return sorted(out, key=lambda p: -int(p.sum()))


def tidy(mask, close, spikes):
    """One solid piece without holes, slits or ragged corners."""
    mask = ~spread(~spread(mask, close), close)
    if not spikes:
        mask = spread(~spread(~mask, SMOOTH), SMOOTH)
    main = pieces(mask)[0]
    outside = np.zeros_like(main)
    for piece in pieces(~main):
        ys, xs = np.nonzero(piece)
        if ys.min() == 0 or xs.min() == 0 or ys.max() == H - 1 or xs.max() == W - 1:
            outside |= piece
    return ~outside


def trace(mask):
    """The outline of a solid piece as pixel corners, clockwise on the picture."""
    padded = np.pad(mask, 1)
    edges = {}
    for y, x in np.argwhere(mask):
        y, x = int(y), int(x)
        if not padded[y, x + 1]:
            edges.setdefault((x, y), []).append((x + 1, y))
        if not padded[y + 1, x + 2]:
            edges.setdefault((x + 1, y), []).append((x + 1, y + 1))
        if not padded[y + 2, x + 1]:
            edges.setdefault((x + 1, y + 1), []).append((x, y + 1))
        if not padded[y + 1, x]:
            edges.setdefault((x, y + 1), []).append((x, y))
    loops = []
    while edges:
        start = at = next(iter(edges))
        loop = []
        while True:
            loop.append(at)
            nexts = edges[at]
            to = nexts.pop()
            if not nexts:
                del edges[at]
            at = to
            if at == start:
                break
        loops.append(loop)
    return max(loops, key=len)


def soften(loop, reach=4):
    """Averages the stairs of pixels away."""
    p = np.array(loop, dtype=float)
    return sum(np.roll(p, k, axis=0) for k in range(-reach, reach + 1)) / (2 * reach + 1)


def simplify(points):
    """Ramer-Douglas-Peucker on a closed line."""
    def run(a, b):
        line = points[a:b + 1]
        d = line[-1] - line[0]
        n = np.hypot(*d)
        rel = line - line[0]
        off = np.abs(rel[:, 0] * d[1] - rel[:, 1] * d[0]) / n if n > 1e-9 else np.hypot(rel[:, 0], rel[:, 1])
        far = int(off.argmax())
        return run(a, a + far) + run(a + far, b) if off[far] > SLACK else [a]
    points = np.vstack([points, points[:1]])
    half = int(np.hypot(*(points - points[0]).T).argmax())
    return points[run(0, half) + run(half, len(points) - 1)]


def triangles(points):
    """Cuts the outline's inside into triangles, as indices into `points`."""
    from mathutils.geometry import tessellate_polygon
    return [t for t in tessellate_polygon([[Vector((x, y, 0.0)) for x, y in points]])]


def blood(outlines):
    out = ["/// What the city's picture shows of each London district, and last of the duelling amphitheatre: its outline as `(u, v)` pairs running clockwise, in ten-thousandths",
           "/// of the picture, and the triangles that fill it, as indices into those pairs.",
           "/// Written by `tools/blender/outline_districts.py`; do not edit by hand.", "namespace rippope.map", ""]
    def table(name, doc, rows):
        starts = [0]
        for row in rows:
            starts.append(starts[-1] + len(row))
        const = name.upper()
        out.append(f"const {const}: [u16; {starts[-1]}] = [")
        out.extend(f"    {', '.join(map(str, row))}," for row in rows)
        out.extend(["]", f"const {const}_FROM: [u64; {len(starts)}] = {starts}", "",
                    f"/// {doc}", f"fn {name}(chapter: u64) -> Vec<u16> {{",
                    f"    if chapter >= {len(rows)} {{ [] }} else {{ {const}[{const}_FROM[chapter]..{const}_FROM[chapter + 1]].to_vec() }}", "}", ""])
    points = [[n for x, y in pts for n in (round(x / W * 10000), round(y / H * 10000))] for pts, _ in outlines]
    table("london_outline_uv", "Corners of district `chapter`'s outline.", points)
    table("london_outline_fill", "Triangles inside district `chapter`'s outline.", [[int(i) for t in tris for i in t] for _, tris in outlines])
    return "\n".join(out).rstrip("\n") + "\n"


def preview(path, seen, outlines):
    img = bpy.data.images.load(str(ROOT / "resources/props/london_atlas.webp"))
    iw, ih = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(ih, iw, 4)[::-1].copy()
    for pts, _ in outlines:
        loop = np.vstack([pts, pts[:1]]) * (iw / W)
        for a, b in zip(loop, loop[1:]):
            for t in np.linspace(0, 1, int(max(2, np.hypot(*(b - a)) * 2))):
                x, y = a + (b - a) * t
                px[max(0, int(y) - 3):int(y) + 4, max(0, int(x) - 3):int(x) + 4, :3] = (1.0, 0.1, 0.9)
    out = bpy.data.images.new("preview", iw, ih)
    out.pixels = px[::-1].ravel()
    out.filepath_raw, out.file_format = path, "PNG"
    out.save()


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    # Looking takes two minutes; `--seen file.npy` keeps what was seen, to try other settings on it.
    kept = pathlib.Path(args[args.index("--seen") + 1]) if "--seen" in args else None
    if kept and kept.exists():
        seen = np.load(kept)
    else:
        seen = look()
        if kept:
            np.save(kept, seen)
    outlines = []
    for ci in range(ARENA + 1):
        pts = simplify(soften(trace(tidy(seen == ci, CLOSE_MORE.get(ci, CLOSE), ci in SPIKES))))
        outlines.append((pts, triangles(pts)))
        print(f"{'amphitheatre' if ci == ARENA else f'district {ci}'}: {int((seen == ci).sum())} px seen, {len(pts)} corners, {len(outlines[-1][1])} triangles")
    (ROOT / "app/rippope/map/london_outlines.blood").write_text(blood(outlines))
    if "--preview" in args:
        preview(args[args.index("--preview") + 1], seen, outlines)


main()
