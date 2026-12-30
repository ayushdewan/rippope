"""Writes the finished city out of Blender as plain data for the ink-and-wash renderer in `tools/ink/`.

    B="/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python"
    $B tools/blender/export_ink.py -- <out_dir> [london] [redhook] [amphitheatre] [b02 .. b10] [ch01 .. ch12] [ch05_glass]

Each scene gets its own folder in `out_dir`: `mesh.bin`, `parts.bin` and the tables `objects`, `materials`, `lights` and `views`.

- `london` is read from `resources/3d/victorian_london.blend`, `redhook` (the plate `cutaway_full`) from `redhook_cutaway.blend`.
- `b02` to `b10` are the basements of Red Hook, each alone inside the building of `redhook_cutaway.blend`. The modules that
  `render_cutaway.py` runs build them, all of them on the floor right below the ground, where the game expects to find them.
- `amphitheatre` and the districts `ch01` to `ch12` have no .blend. They are built by the same modules that `render_districts.py` runs.
- Cameras, sizes and crops come from the render scripts, and the camera saved in a .blend must agree with them.

Nothing is ever saved back: no .blend, no picture, no anchors.
"""

from __future__ import annotations

import importlib
import math
import pathlib
import sys
from collections import Counter
from functools import cache, partial

sys.dont_write_bytecode = True

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

THIS_DIR = pathlib.Path(__file__).resolve().parent
BLENDS = THIS_DIR.parent.parent / "resources" / "3d"
for folder in (THIS_DIR / "london", THIS_DIR):
    sys.path.insert(0, str(folder))

import coords  # noqa: E402
import london_coords as lc  # noqa: E402
import render_cutaway  # noqa: E402
import render_districts  # noqa: E402
from district_cutaways import DISTRICT_CUTAWAYS, cutaway_spec  # noqa: E402

WELD = 2e-5          # points of one object closer than this become one; the shortest edge in the city is about 5e-5
SMOOTH_BIT = 1 << 31
LONDON_SIZE = (2880, 1800)  # `LDN_WIDTH` in render_london.py


# ---------------------------------------------------------------------------------------------------------------------
# Scenes
# ---------------------------------------------------------------------------------------------------------------------
def open_blend(name: str) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(BLENDS / name), load_ui=False)


def check_camera(location, target) -> None:
    """The camera in the file has to be the one the render script would set up."""
    cam = bpy.context.scene.camera
    want = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    want.translation = Vector(location)
    off = max(abs(a - b) for r, s in zip(cam.matrix_world, want) for a, b in zip(r, s))
    assert off < 1e-4, f"{cam.name} is {off} away from the render script's camera"


def load_london():
    open_blend("victorian_london.blend")
    check_camera(lc.CAM_LOCATION, lc.CAM_TARGET)
    data = bpy.context.scene.camera.data
    assert data.type == "PERSP" and abs(data.lens - lc.CAM_LENS) < 1e-5 and data.sensor_width == lc.CAM_SENSOR_MM
    return [("london_atlas", LONDON_SIZE, (0, 0, *LONDON_SIZE))]


def plate_view(name: str):
    """`(name, whole frame, kept rectangle)` in pixels, by the rule of `coords.frame_plate`."""
    kind = coords.plate_kind(name)
    w = coords.FRAME_WIDTHS.get(kind, coords.RENDER_WIDTH)
    h = round(w / coords.RENDER_ASPECT)
    u, v, cw, ch = coords.CROPS.get(kind, (0.0, 0.0, 1.0, 1.0))
    return f"cutaway_{name}", (w, h), (round(u * w), round(v * h), round(cw * w), round(ch * h))


def open_redhook() -> None:
    open_blend("redhook_cutaway.blend")
    check_camera(coords.CAM_LOCATION, coords.CAM_TARGET)
    data = bpy.context.scene.camera.data
    assert data.type == "ORTHO" and abs(data.ortho_scale - coords.CAM_ORTHO_SCALE) < 1e-5


def load_redhook():
    open_redhook()
    return [plate_view(n) for n in ("full", "shell", "z0", "lift", "b01")]


def load_basement(tag: str):
    """The empty building with basement `tag` in it. What the building hides of a basement is cut off its picture, so it comes along."""
    open_redhook()
    for name in (coords.COLL_Z0, coords.COLL_LIFT, coords.COLL_Z1, coords.COLL_Z2):
        for obj in list(bpy.data.collections[name].objects):
            bpy.data.objects.remove(obj, do_unlink=True)
    _, module, function = next(spec for spec in render_cutaway.BASEMENT_SPECS if spec[0] == tag)
    render_cutaway.build_basement_into_collection(module, function, coords.COLL_Z1)
    return [plate_view(tag)]


@cache
def set_letters_apart() -> None:
    """Three builders melt their lettering into the mesh of whatever has its color. The pen writes letters, it does not draw them,
    so they become objects of their own, with `_txt` in the name as in all other buildings."""
    from district_cutaways import ch01_sorting_mills, ch03_big_ben, ch09_fleet_press
    from victorian_kit import Kit

    def apart(write):
        def writing(kit, *args, **more):
            if "weight" in more or write.__name__ == "lettering":
                # Dark letters were cut fine there to leave room for an outline, which the pen does not give them.
                more["weight"] = max(more.get("weight") or 0.0, min(0.007, more.get("size", 0.3) * 0.03))
            kit._bms, kit.letters = getattr(kit, "letters", {}), kit._bms
            write(kit, *args, **more)
            kit._bms, kit.letters = kit.letters, kit._bms
        return writing

    for owner, name in ((ch01_sorting_mills, "_letters"), (ch03_big_ben, "_words"), (ch09_fleet_press.PlateKit, "lettering")):
        setattr(owner, name, apart(getattr(owner, name)))
    finish = Kit.finish

    def finish_both(kit):
        finish(kit)
        if letters := getattr(kit, "letters", None):
            prefix, kit.prefix, kit._bms, kit.letters = kit.prefix, f"{kit.prefix}_txt", letters, {}
            finish(kit)
            kit.prefix = prefix

    Kit.finish = finish_both


def set_dials_apart(collection) -> None:
    """The faces of clocks above the eaves, which shine at night, become objects named `_dial`: round, flat pieces of white."""
    for obj in list(collection.objects):
        if not obj.name.endswith("_paper"):
            continue
        whole, dials = bmesh.new(), bmesh.new()
        whole.from_mesh(obj.data)
        left = set(whole.verts)
        while left:
            piece, open_ = set(), [left.pop()]
            while open_:
                vert = open_.pop()
                piece.add(vert)
                near = {e.other_vert(vert) for e in vert.link_edges} & left
                left -= near
                open_ += near
            low, high = (Vector(f(v.co[i] for v in piece) for i in range(3)) for f in (min, max))
            size = high - low
            if low.z > coords.EAVES_Z and size.y < 0.06 and size.x > 0.25 and abs(size.x / size.z - 1) < 0.02:
                copies = {v: dials.verts.new(v.co) for v in piece}
                for face in {f for v in piece for f in v.link_faces}:
                    dials.faces.new([copies[v] for v in face.verts])
                bmesh.ops.delete(whole, geom=list(piece), context="VERTS")
        if dials.verts:
            whole.to_mesh(obj.data)
            mesh = bpy.data.meshes.new(f"{obj.name}_dial")
            dials.to_mesh(mesh)
            mesh.materials.append(obj.data.materials[0])
            collection.objects.link(bpy.data.objects.new(mesh.name, mesh))
        whole.free()
        dials.free()


def load_district(plate: str):
    set_letters_apart()
    render_districts.clear_scene_safely()
    rig = coords.get_or_create_collection(coords.COLL_RIG, clear=True)
    coords.setup_cutaway_camera(rig)
    render_districts.es.setup_engraving_daylight(rig, is_cutaway=True)
    module, slug, _ = cutaway_spec(plate)
    building = coords.get_or_create_collection(f"District_{plate.upper()}_{slug}", clear=True)
    importlib.import_module(f"district_cutaways.{module}").build_district_cutaway(building)
    if plate != "arena":
        set_dials_apart(building)
    if plate == "ch05":
        # The sign is written in the pale green of the girders. Without an outline that is hard to read, so it gets a row of its own.
        letters = bpy.data.objects["Ch05_Shell_txt0"].data
        letters.materials[0] = letters.materials[0].copy()
        letters.materials[0].name = "CH05_sign"
    check_camera(coords.CAM_LOCATION, coords.CAM_TARGET)
    return [plate_view(plate)]


def load_glass(plate: str):
    """The same building with solid panes. The renderer leaves out a pane with nothing behind it, so `draw.py` takes them from here."""
    views = load_district(plate)
    for mat in bpy.data.materials:
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if mat.node_tree else None
        if bsdf and bsdf.inputs["Alpha"].default_value < 0.5:
            bsdf.inputs["Alpha"].default_value = 1.0
    return views


SCENES = {"london": load_london, "redhook": load_redhook, "amphitheatre": partial(load_district, "arena")}
SCENES |= {spec[0]: partial(load_basement, spec[0]) for spec in render_cutaway.BASEMENT_SPECS if spec[0] != "b01"}
SCENES |= {f"ch{c:02d}": partial(load_district, f"ch{c:02d}") for c in DISTRICT_CUTAWAYS} | {"ch05_glass": partial(load_glass, "ch05")}


# ---------------------------------------------------------------------------------------------------------------------
# Meshes
# ---------------------------------------------------------------------------------------------------------------------
def collection_paths() -> dict:
    """Object name -> `Outer/Inner` path of its collection; objects that a render would leave out are missing."""
    paths = {}

    def walk(layer, path, hidden):
        coll = layer.collection
        hidden = hidden or layer.exclude or layer.holdout or layer.indirect_only or coll.hide_render
        for obj in coll.objects:
            if not hidden and not obj.hide_render:
                paths.setdefault(obj.name, path or coll.name)
        for child in layer.children:
            walk(child, f"{path}/{child.name}" if path else child.name, hidden)

    walk(bpy.context.view_layer.layer_collection, "", False)
    return paths


def label_parts(tris: np.ndarray, n_verts: int) -> np.ndarray:
    """Number the pieces of a mesh whose triangles hang together by edges that exactly two triangles share."""
    n = len(tris)
    a = np.concatenate([tris[:, 0], tris[:, 1], tris[:, 2]]).astype(np.int64)
    b = np.concatenate([tris[:, 1], tris[:, 2], tris[:, 0]]).astype(np.int64)
    key = np.minimum(a, b) * n_verts + np.maximum(a, b)
    owner = np.tile(np.arange(n), 3)
    order = np.argsort(key, kind="stable")
    key, owner = key[order], owner[order]
    start = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    pairs = start[np.diff(np.r_[start, len(key)]) == 2]
    p, q = owner[pairs], owner[pairs + 1]
    label = np.arange(n)
    while True:  # hook the larger root under the smaller one, then flatten
        lp, lq = label[p], label[q]
        if np.array_equal(lp, lq):
            break
        np.minimum.at(label, np.maximum(lp, lq), np.minimum(lp, lq))
        while not np.array_equal(label, label[label]):
            label = label[label]
    return np.unique(label, return_inverse=True)[1].ravel()


def face_outward(co: np.ndarray, tris: np.ndarray, part: np.ndarray, solid: np.ndarray, to_eye, stats: Counter) -> np.ndarray:
    """Turn whole pieces over until they face out. Within a piece the winding is already even.

    A closed piece has a positive volume about its middle. An open one counts the side that the camera sees as its outside;
    where both sides show, as on a boat, the volume decides again. `solid` marks the triangles that can hide others.
    """
    n = part.max() + 1
    p = co[tris].astype(np.float64)
    cross = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    size = np.linalg.norm(cross, axis=1)
    centre = p.mean(axis=1)
    total = np.bincount(part, size, n)
    middle = np.stack([np.bincount(part, centre[:, i] * size, n) for i in range(3)], 1) / total[:, None]
    rel = centre - middle[part]
    volume = np.bincount(part, (cross * rel).sum(1), n)
    reach = np.sqrt(np.bincount(part, (rel * rel).sum(1) * size, n) / total)

    a, b = tris.ravel(), tris[:, [1, 2, 0]].ravel()
    _, edge, uses = np.unique(np.minimum(a, b) * len(co) + np.maximum(a, b), return_inverse=True, return_counts=True)
    is_open = np.bincount(np.repeat(part, 3), uses[edge.ravel()] != 2, n) > 0
    hollow = np.abs(volume) > 0.2 * total * reach

    facing = (cross * to_eye(centre)).sum(1)
    score = np.bincount(part, facing, n)
    # If an open piece shows the camera both sides of its winding, ask which of its triangles are really in sight.
    folded = is_open & (np.bincount(part, facing > 0, n) > 0) & (np.bincount(part, facing < 0, n) > 0)
    tree = BVHTree.FromPolygons(co.tolist(), tris[solid].tolist(), all_triangles=True)
    front, back = np.zeros(n), np.zeros(n)
    asked = np.flatnonzero(folded[part])
    for weights in ((0.34, 0.33, 0.33), (0.8, 0.1, 0.1), (0.1, 0.8, 0.1), (0.1, 0.1, 0.8)):
        spots = np.einsum("j,ijk->ik", np.array(weights), p[asked])
        for i, spot, towards in zip(asked, spots.tolist(), to_eye(spots).tolist()):
            towards = Vector(towards).normalized()
            if tree.ray_cast(Vector(spot) + towards * 1e-3, towards)[0] is None:
                (front if facing[i] > 0 else back)[part[i]] += abs(facing[i])
    seen = front + back
    clear = folded & (seen > 0) & (np.maximum(front, back) > 0.9 * seen)
    score = np.where(folded & (seen > 0), front - back, score)
    by_eye = is_open & (~folded | clear | ~hollow)

    turn = np.where(by_eye, score < 0, volume < 0)
    stats.update({"parts": int(n), "open parts": int(is_open.sum()), "asked by ray": int(folded.sum()), "parts turned over": int(turn.sum())})
    out = tris.copy()
    out[turn[part]] = out[turn[part]][:, [0, 2, 1]]
    return out


def read_mesh(obj, depsgraph, stats: Counter):
    """World-space points, triangles, slot of each triangle, smooth flags and piece numbers of one object."""
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    slots = [s.material for s in evaluated.material_slots]
    bm = bmesh.new()
    bm.from_mesh(mesh)
    evaluated.to_mesh_clear()
    bm.transform(obj.matrix_world)
    stats["points before welding"] += len(bm.verts)
    n_faces = len(bm.faces)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=WELD)
    stats["faces lost in welding"] += n_faces - len(bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.index_update()
    loops = bm.calc_loop_triangles()
    if not loops:
        bm.free()
        return None
    co = np.array([v.co[:] for v in bm.verts], dtype=np.float32)
    tris = np.array([[l.vert.index for l in t] for t in loops], dtype=np.int64)
    slot = np.array([t[0].face.material_index for t in loops], dtype=np.int64)
    smooth = np.array([t[0].face.smooth for t in loops], dtype=bool)
    bm.free()

    p = co[tris].astype(np.float64)
    area = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    keep = area > 1e-12
    stats["triangles without area"] += int((~keep).sum())
    tris, slot, smooth = tris[keep], slot[keep], smooth[keep]
    if not len(tris):
        return None
    used, tris = np.unique(tris, return_inverse=True)
    co, tris = co[used], tris.reshape(-1, 3)
    return co, tris, slot, smooth, label_parts(tris, len(co)), slots


# ---------------------------------------------------------------------------------------------------------------------
# Materials, lights and views
# ---------------------------------------------------------------------------------------------------------------------
def material_row(mat):
    """Base colour, emission, roughness, metallic and alpha. The hatching and blotches painted over the colour are left out."""
    nodes = mat.node_tree.nodes
    bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:  # the haze: a clear sheet that glows a little
        glow = next(n for n in nodes if n.type == "EMISSION")
        mix = next(n for n in nodes if n.type == "MIX_SHADER")
        power = glow.inputs["Strength"].default_value
        return [0, 0, 0, *(c * power for c in glow.inputs["Color"].default_value[:3]), 1, 0, mix.inputs[0].default_value]
    # `make_engraved_material` stores the plain colour only in its shadow tint, 42% colour and 58% ink.
    link = bsdf.inputs["Base Color"].links
    if link:
        hatch = link[0].from_node
        ink = hatch.inputs[7].default_value[:3]
        shade = hatch.inputs[6].links[0].from_node.inputs[7].default_value[:3]
        base = [min(1.0, max(0.0, (s - 0.58 * i) / 0.42)) for s, i in zip(shade, ink)]
    else:
        base = bsdf.inputs["Base Color"].default_value[:3]
    power = bsdf.inputs["Emission Strength"].default_value
    glow = [c * power for c in bsdf.inputs["Emission Color"].default_value[:3]]
    return [*base, *glow, *(bsdf.inputs[k].default_value for k in ("Roughness", "Metallic", "Alpha"))]


def light_rows():
    # The lamps of the rig first, whatever a room brings along, so that --indoor means the same rows in every scene.
    rig = bpy.data.collections.get(coords.COLL_RIG)
    for obj in sorted(bpy.context.scene.objects, key=lambda o: rig is None or o.name not in rig.objects):
        if obj.type != "LIGHT" or obj.hide_render:
            continue
        light = obj.data
        direction = obj.matrix_world.to_3x3() @ Vector((0, 0, -1))
        size = {"SUN": lambda: light.angle, "AREA": lambda: light.size}.get(light.type, lambda: light.shadow_soft_size)()
        yield [light.type, *obj.matrix_world.translation, *direction.normalized(), *light.color, light.energy, size]


def view_row(name, frame, kept):
    """The crop goes into the projection, so clip space covers exactly the pixels of the finished plate."""
    cam = bpy.context.scene.camera
    w, h = frame
    x, y, pw, ph = kept
    project = cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=w, y=h, scale_x=1.0, scale_y=1.0)
    crop = Matrix.Identity(4)
    crop[0][0], crop[0][3] = w / pw, (w - 2 * x) / pw - 1.0
    crop[1][1], crop[1][3] = h / ph, 1.0 - (h - 2 * y) / ph
    to_camera = cam.matrix_world.normalized().inverted()
    return [name, cam.data.type, pw, ph, *(c for r in to_camera for c in r), *(c for r in crop @ project for c in r)]


def write_table(path: pathlib.Path, header, rows) -> None:
    def cell(value):
        return f"{value:.9g}" if isinstance(value, float) else str(value)

    lines = ["\t".join(header)] + ["\t".join(cell(v) for v in row) for row in rows]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------------------------------------------------
def export(scene: str, out: pathlib.Path) -> None:
    views = SCENES[scene]()
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    assert not any(i.is_instance for i in depsgraph.object_instances), "instances would have to be made real first"
    cam = bpy.context.scene.camera
    eye, ahead = np.array(cam.matrix_world.translation), np.array(cam.matrix_world.to_3x3() @ Vector((0, 0, -1)))
    to_eye = (lambda p: eye - p) if cam.data.type == "PERSP" else (lambda p: np.broadcast_to(-ahead, p.shape))

    stats, paths = Counter(), collection_paths()
    points, faces, parts, objects, materials = [], [], [], [], {}
    n_points = n_parts = 0
    for obj in bpy.context.scene.objects:
        if obj.type not in ("MESH", "CURVE", "SURFACE", "META", "FONT") or obj.name not in paths:
            continue
        got = read_mesh(obj, depsgraph, stats)
        if got is None:
            stats["empty objects"] += 1
            continue
        co, tris, slot, smooth, part, slots = got
        assert slots and all(slots), f"{obj.name} has an empty material slot"
        numbers = np.array([materials.setdefault(m.name, len(materials)) for m in slots], dtype=np.uint32)
        row = np.empty((len(tris), 5), dtype="<u4")
        row[:, :3] = tris + n_points
        row[:, 3] = len(objects)
        row[:, 4] = numbers[np.minimum(slot, len(slots) - 1)] | np.where(smooth, SMOOTH_BIT, 0).astype(np.uint32)
        objects.append((len(objects), obj.name, paths[obj.name]))
        points.append(co)
        faces.append(row)
        parts.append(part + n_parts)
        n_points += len(co)
        n_parts += int(part.max()) + 1

    points, faces, parts = np.concatenate(points), np.concatenate(faces), np.concatenate(parts)
    material_rows = [[i, name, *material_row(bpy.data.materials[name])] for name, i in materials.items()]
    alpha = np.array([row[-1] for row in material_rows])
    solid = alpha[faces[:, 4] & (SMOOTH_BIT - 1)] >= 0.5
    faces[:, :3] = face_outward(points, faces[:, :3].astype(np.int64), parts, solid, to_eye, stats)

    folder = out / scene
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "READY").unlink(missing_ok=True)
    with open(folder / "mesh.bin", "wb") as f:
        f.write(b"INK1" + np.array([len(points), len(faces)], dtype="<u4").tobytes())
        f.write(points.astype("<f4").tobytes())
        f.write(faces.tobytes())
    (folder / "parts.bin").write_bytes(parts.astype("<u4").tobytes())
    write_table(folder / "objects.tsv", ("index", "name", "collection"), objects)
    write_table(
        folder / "materials.tsv",
        "index name base_r base_g base_b emission_r emission_g emission_b roughness metallic alpha".split(),
        material_rows,
    )
    write_table(folder / "lights.tsv", "type px py pz dx dy dz r g b energy size".split(), light_rows())
    write_table(
        folder / "views.tsv",
        ["name", "projection", "width", "height", *(f"view_{r}{c}" for r in range(4) for c in range(4)), *(f"clip_{r}{c}" for r in range(4) for c in range(4))],
        [view_row(*v) for v in views],
    )
    print(f"[export_ink] {scene}: {len(points)} points, {len(faces)} triangles, {len(objects)} objects, {len(materials)} materials, {dict(stats)}")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not args or set(args[1:]) - set(SCENES):
        sys.exit(f"usage: ... --python export_ink.py -- <out_dir> [{'] ['.join(SCENES)}]")
    for name in args[1:] or SCENES:
        export(name, pathlib.Path(args[0]).resolve())
