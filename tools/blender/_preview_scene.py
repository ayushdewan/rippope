"""Runs inside Blender for `preview.py`."""
import importlib
import os
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "london")]
import bpy  # noqa: E402
import coords  # noqa: E402
import engraving_style as es  # noqa: E402

plate, out = os.environ["PV_PLATE"], os.environ["PV_OUT"]
floor, district = os.environ["PV_FLOOR"], os.environ["PV_DISTRICT"]
final = bool(os.environ["PV_FINAL"])
only = [m for m in os.environ["PV_ONLY"].split(",") if m]
t0 = time.time()
scene = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)


def crop(u0, u1, v0, v1):
    r = scene.render
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x = max(0, u0), min(1, u1)
    r.border_min_y, r.border_max_y = max(0, 1 - v1), min(1, 1 - v0)


if plate == "london":
    import london_coords as lc
    import render_london as rl

    for mod, fn in rl.BUILDER_SPECS:
        if not only or mod in only:
            getattr(importlib.import_module(mod), fn)()
    rig = lc.get_or_create_collection(lc.COLL_RIG)
    rl.setup_camera(rig)
    k = (2.2 if district else 1.0) * (1.0 if final else 0.75)
    es.configure_engraving_cycles(samples=40 if final else 10, res_x=int(1600 * k), res_y=int(1000 * k), freestyle_thickness=1.10 * k ** 0.6)
    es.setup_engraving_world()
    es.setup_engraving_daylight(rig, is_cutaway=False)
    if district:
        x, y, top = lc.ARENA if district == "15" else (lambda s: (s.x, s.y, s.beacon_z))(lc.MAP_DISTRICTS[int(district)])
        u, v = lc.project_world_to_uv(x, y, top * 0.45)
        crop(u - 0.13, u + 0.13, v - 0.17, v + 0.14)
else:
    slot = None
    if plate == "kit":
        from _kit_showcase import build_showcase

        build_showcase(coords.get_or_create_collection("Kit"))
    elif plate.startswith("ch") or plate == "arena":
        from district_cutaways import cutaway_spec

        mod = importlib.import_module("district_cutaways." + cutaway_spec(plate)[0])
        mod.build_district_cutaway(coords.get_or_create_collection("District"))
    else:
        import loom_floor
        import render_cutaway as rc
        import shell

        shell.build_shell()
        if plate == "z0":
            loom_floor.build_loom_floor()
            slot = 0
        elif plate != "shell":
            _, m, f = next(s for s in rc.BASEMENT_SPECS if s[0] == plate)
            rc.build_basement_into_collection(m, f, coords.COLL_Z1)
            slot = 1
    rig = coords.get_or_create_collection(coords.COLL_RIG)
    coords.setup_cutaway_camera(rig)
    if floor:
        slot = int(floor)
    k = (2.0 if slot is not None else 1.0) * (1.0 if final else 0.75)
    es.configure_engraving_cycles(samples=36 if final else 10, res_x=int(1600 * k), res_y=int(1000 * k), transparent=True, freestyle_thickness=1.25 * k ** 0.6)
    es.setup_engraving_world(transparent=True)
    es.setup_engraving_daylight(rig, is_cutaway=True)
    if slot is not None:
        v = 0.352 + slot * coords.SLOT_DV
        crop(0.17, 0.90 if coords.plate_kind(plate) == "building" else 0.83, v - 0.17, v + 0.09)

meshes = [o for o in scene.objects if o.type == "MESH"]
print(f"PV {plate}: {len(meshes)} meshes, {sum(len(o.data.polygons) for o in meshes)} faces, build {time.time() - t0:.0f}s,", flush=True)
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
