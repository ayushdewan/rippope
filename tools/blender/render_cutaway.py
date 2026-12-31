"""Master Blender 5.3.1 Orthographic Copperplate Engraving Cutaway Renderer (Red Hook).

Builds & renders the Red Hook Textile Factory 3-bay orthographic cutaway using:
  - `coords.setup_cutaway_camera(rig_coll)` (exact constant `SLOT_DV`)
  - `engraving_style` (Cycles Metal GPU + OIDN + Freestyle sepia ink `1.25px` + daylight)
  - `engraving_postpass.py` (`cutaway_alpha` for transparent layers, `cutaway_opaque` for full)

Produces:
  - `resources/props/cutaway_full.webp`    (opaque Z0 + B1 + B2 showcase plate)
  - `resources/props/cutaway_shell.webp`   (transparent RGBA masonry shell)
  - `resources/props/cutaway_z0.webp`      (transparent RGBA Floor 1 Syntax Looms)
  - `resources/props/cutaway_lift.webp`    (transparent RGBA brass freight elevator cage)
  - `resources/props/cutaway_b01.webp` .. `cutaway_b10.webp`
                                           (10 unique Red Hook basements at Slot 1,
                                            RH_Shell holdout, transparent RGBA)
  - `resources/3d/cutaway_anchors.json`    (exact orthographic UV anchors + `slot_dv`)
  - `resources/3d/redhook_cutaway.blend`

Run headless via Blender CLI, from the root of the repository:
    /Applications/Blender.app/Contents/MacOS/Blender --background \
        --python tools/blender/render_cutaway.py

Optional environment variables:
    RH_SAMPLES=40          Cycles samples per plate (default: 40)
    RH_ONLY=full,b04,b10   Comma-separated subset of plates to render
    RH_SKIP_RENDER=1       Build .blend + cutaway_anchors.json without rendering

CRITICAL RULE: Never calls `bpy.ops.wm.read_factory_settings()`.
"""

from __future__ import annotations

import importlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time
from typing import Dict, Iterable, List, Optional, Tuple

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

THIS_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = THIS_DIR.parent.parent
OUT_3D_DIR = REPO_ROOT / "resources" / "3d"
OUT_PROPS_DIR = REPO_ROOT / "resources" / "props"
TMP_PNG_DIR = OUT_3D_DIR / "_renders_tmp"
POSTPASS_SCRIPT = THIS_DIR / "engraving_postpass.py"
# Blender does not get the shell's PATH when it is started from the Finder.
UV_BIN = shutil.which("uv") or str(pathlib.Path.home() / ".local" / "bin" / "uv")

if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import coords  # noqa: E402
import engraving_style as es  # noqa: E402

BASEMENT_SPECS: List[Tuple[str, str, str]] = [
    ("b01", "redhook_basements.b01_cisterns",  "build_b01"),
    ("b02", "redhook_basements.b02_millworks", "build_b02"),
    ("b03", "redhook_basements.b03_clockwork", "build_b03"),
    ("b04", "redhook_basements.b04_conduits",  "build_b04"),
    ("b05", "redhook_basements.b05_archives",  "build_b05"),
    ("b06", "redhook_basements.b06_alchemy",   "build_b06"),
    ("b07", "redhook_basements.b07_linotype",  "build_b07"),
    ("b08", "redhook_basements.b08_boilers",   "build_b08"),
    ("b09", "redhook_basements.b09_viaduct",   "build_b09"),
    ("b10", "redhook_basements.b10_cathedral", "build_b10"),
]


# ---------------------------------------------------------------------------
# Safe scene clearing (NEVER read_factory_settings!)
# ---------------------------------------------------------------------------
def clear_scene_safely() -> None:
    scene = bpy.context.scene
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for coll in list(bpy.data.collections):
        bpy.data.collections.remove(coll)
    for group in (
        bpy.data.meshes,
        bpy.data.lights,
        bpy.data.cameras,
        bpy.data.materials,
        bpy.data.curves,
    ):
        for item in list(group):
            if item.users == 0:
                group.remove(item)
    scene.camera = None


def purge_unused_meshes() -> None:
    for mesh in list(bpy.data.meshes):
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)


# ---------------------------------------------------------------------------
# Collection visibility / holdout / indirect-only management
# ---------------------------------------------------------------------------
def _find_layer_collection(root_lc, name: str):
    if root_lc.name == name:
        return root_lc
    for child in root_lc.children:
        found = _find_layer_collection(child, name)
        if found is not None:
            return found
    return None


def configure_holdout_freestyle_compositor(enable: bool) -> None:
    """Clip Freestyle ink lines strictly to the depth-tested Cycles holdout alpha mask.

    When rendering a single floor layer (`z0`, `b01..b10`) with `RH_Shell` as a
    Cycles `holdout`, Blender's Freestyle pass normally ignores holdout occlusion
    and draws stray ink borders over transparent pixels. Routing `Freestyle` as a
    render pass and multiplying its alpha by Cycles `Alpha` eliminates every stray
    holdout line with zero extra render time!
    """
    scene = bpy.context.scene
    vl = bpy.context.view_layer
    if not enable:
        vl.freestyle_settings.as_render_pass = False
        scene.render.use_compositing = False
        return

    vl.freestyle_settings.as_render_pass = True
    scene.render.use_compositing = True

    nt = bpy.data.node_groups.get("RH_HoldoutMaskFreestyle")
    if nt is None:
        nt = bpy.data.node_groups.new("RH_HoldoutMaskFreestyle", "CompositorNodeTree")
        nt.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    else:
        nt.nodes.clear()

    scene.compositing_node_group = nt
    rl = nt.nodes.new("CompositorNodeRLayers")
    sep = nt.nodes.new("CompositorNodeSeparateColor")
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.use_clamp = True
    sa = nt.nodes.new("CompositorNodeSetAlpha")
    ao = nt.nodes.new("CompositorNodeAlphaOver")
    out = nt.nodes.new("NodeGroupOutput")

    nt.links.new(rl.outputs["Freestyle"], sep.inputs["Image"])
    nt.links.new(sep.outputs["Alpha"], mul.inputs[0])
    nt.links.new(rl.outputs["Alpha"], mul.inputs[1])
    nt.links.new(rl.outputs["Freestyle"], sa.inputs[0])
    nt.links.new(mul.outputs["Value"], sa.inputs[1])
    nt.links.new(rl.outputs["Image"], ao.inputs[0])
    nt.links.new(sa.outputs["Image"], ao.inputs[1])
    nt.links.new(ao.outputs["Image"], out.inputs["Image"])


def set_pass_visibility(
    visible: Iterable[str],
    holdout: Iterable[str] = (),
    indirect_only: Iterable[str] = (),
    film_transparent: bool = True,
) -> None:
    scene = bpy.context.scene
    scene.render.film_transparent = film_transparent
    scene.render.image_settings.color_mode = "RGBA" if film_transparent else "RGB"
    es.setup_engraving_world(transparent=film_transparent)

    root_lc = bpy.context.view_layer.layer_collection
    visible_list = list(visible)
    visible_set = set(visible_list) | {coords.COLL_RIG}
    holdout_set = set(holdout)
    indirect_set = set(indirect_only)

    # Restrict Freestyle ink strictly to the single visible layer on transparent
    # passes so holdout/indirect collections NEVER leak floating ink borders!
    fs = bpy.context.view_layer.freestyle_settings
    if len(fs.linesets) > 0:
        ls = fs.linesets[0]
        if len(visible_list) == 1:
            target_coll = bpy.data.collections.get(visible_list[0])
            ls.select_by_collection = target_coll is not None
            ls.collection_negation = "INCLUSIVE"
            ls.collection = target_coll
        else:
            ls.select_by_collection = False
            ls.collection = None

    configure_holdout_freestyle_compositor(enable=bool(holdout_set))

    all_colls = (
        coords.COLL_SHELL,
        coords.COLL_LIFT,
        coords.COLL_Z0,
        coords.COLL_Z1,
        coords.COLL_Z2,
        coords.COLL_RIG,
    )
    for cname in all_colls:
        lc = _find_layer_collection(root_lc, cname)
        if lc is None:
            continue
        lc.exclude = False
        lc.holdout = cname in holdout_set
        lc.indirect_only = cname in indirect_set
        if cname not in visible_set and cname not in holdout_set and cname not in indirect_set:
            lc.exclude = True


# ---------------------------------------------------------------------------
# Dynamic Basement Builder (Slot 1 default, optional vertical Z shift for Slot 2)
# ---------------------------------------------------------------------------
def build_basement_into_collection(
    mod_name: str,
    fn_name: str,
    coll_name: str,
    z_shift: float = 0.0,
) -> None:
    coll = coords.get_or_create_collection(coll_name, clear=True)
    purge_unused_meshes()

    mod = importlib.import_module(mod_name)
    importlib.reload(mod)
    builder = getattr(mod, fn_name, None)
    if builder is None:
        # Graceful fallback if a module named its entry `build`
        builder = getattr(mod, "build")
    builder(coll)

    if abs(z_shift) > 1e-6:
        for obj in coll.objects:
            if obj.parent is None:
                obj.location.z += z_shift
    bpy.context.view_layer.update()


# ---------------------------------------------------------------------------
# Orthographic Camera Projection -> resources/3d/cutaway_anchors.json
# ---------------------------------------------------------------------------
def project_point(scene, cam_obj, pt: Tuple[float, float, float]) -> Tuple[float, float, float]:
    co = world_to_camera_view(scene, cam_obj, Vector(pt))
    u = round(float(co.x), 6)
    v = round(float(1.0 - co.y), 6)
    z = round(float(co.z), 4)
    return (u, v, z)


def export_anchors(scene, cam_obj, out_path: pathlib.Path) -> dict:
    bpy.context.view_layer.update()
    floors_data = []
    for depth, z_val in enumerate(coords.FLOOR_ZS):
        rooms_uv = []
        for rx, ry, rz in coords.ROOM_COORDS_BY_DEPTH[depth]:
            u, v, _ = project_point(scene, cam_obj, (rx, ry, rz + coords.ROOM_MARKER_Z_OFFSET))
            rooms_uv.append([u, v])

        tab_u, tab_v, _ = project_point(scene, cam_obj, coords.FLOOR_TAB_ANCHORS_3D[depth])
        lift_u, lift_v, _ = project_point(scene, cam_obj, coords.ELEVATOR_ANCHORS_3D[depth])
        floors_data.append(
            {
                "depth": depth,
                "z_world": z_val,
                "tab_uv": [tab_u, tab_v],
                "lift_uv": [lift_u, lift_v],
                "rooms": rooms_uv,
            }
        )

    elev_stops = {str(f["depth"]): f["lift_uv"] for f in floors_data}
    dv_01 = round(elev_stops["1"][1] - elev_stops["0"][1], 6)
    dv_12 = round(elev_stops["2"][1] - elev_stops["1"][1], 6)
    slot_dv = round(float(coords.SLOT_DV), 6)

    lights_uv: Dict[str, List[List[float]]] = {}
    for group_name, pts in coords.KEY_LIGHTS_3D.items():
        lights_uv[group_name] = [
            [u, v] for (u, v, _) in (project_point(scene, cam_obj, p) for p in pts)
        ]

    envelope_pts = [
        (x, y, z)
        for x in (coords.X_MIN - coords.WALL_THICKNESS, coords.X_MAX + coords.WALL_THICKNESS)
        for y in (coords.Y_MIN, coords.Y_MAX + coords.WALL_THICKNESS)
        for z in (coords.FOUNDATION_Z, coords.ROOF_PEAK_Z)
    ] + [
        (coords.SMOKESTACK_XY[0], coords.SMOKESTACK_XY[1], coords.SMOKESTACK_TOP_Z),
        (coords.ELEVATOR_XY[0] - 0.6, coords.ELEVATOR_XY[1] - 0.6, coords.ELEVATOR_Z_MAX + 0.9),
    ]
    proj_env = [project_point(scene, cam_obj, p) for p in envelope_pts]
    bounds_uv = {
        "u_min": min(p[0] for p in proj_env),
        "u_max": max(p[0] for p in proj_env),
        "v_min": min(p[1] for p in proj_env),
        "v_max": max(p[1] for p in proj_env),
    }

    payload = {
        "width": coords.RENDER_WIDTH,
        "height": coords.RENDER_HEIGHT,
        "aspect": coords.RENDER_ASPECT,
        "slot_dv": slot_dv,
        "camera": {
            "type": coords.CAM_TYPE,
            "ortho_scale": coords.CAM_ORTHO_SCALE,
            "ortho_height": round(coords.CAM_ORTHO_HEIGHT, 4),
            "location": [round(c, 4) for c in coords.CAM_LOCATION],
            "target": list(coords.CAM_TARGET),
            "azimuth_deg": coords.CAM_AZIMUTH_DEG,
            "elevation_deg": coords.CAM_ELEVATION_DEG,
        },
        "bounds_uv": bounds_uv,
        "elevator": {
            "top_uv": elev_stops["0"],
            "mid_uv": elev_stops["1"],
            "bottom_uv": elev_stops["2"],
            "stops": elev_stops,
            "dv_0_to_1": dv_01,
            "dv_1_to_2": dv_12,
            "slot_dv": slot_dv,
        },
        "floors": floors_data,
        "lights": lights_uv,
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"[render_cutaway] Wrote {out_path} (slot_dv={slot_dv}, dv01={dv_01}, dv12={dv_12})", flush=True)
    return payload


# ---------------------------------------------------------------------------
# Engraving Post-Pass Runner -> .webp
# ---------------------------------------------------------------------------
def run_postpass(png_path: pathlib.Path, webp_path: pathlib.Path, mode: str, scale: float) -> None:
    webp_path.parent.mkdir(parents=True, exist_ok=True)
    if mode == "cutaway_alpha":
        # Strip sub-threshold Cycles transmissive-holdout dust (alpha <= 8) before post-pass
        scrub = (
            "import sys, numpy as np; from PIL import Image; "
            "p = sys.argv[1]; arr = np.asarray(Image.open(p).convert('RGBA')).copy(); "
            "m = arr[:, :, 3] <= 8; arr[m] = 0; "
            "Image.fromarray(arr, mode='RGBA').save(p)"
        )
        subprocess.run([UV_BIN, "run", "--with", "pillow", "--with", "numpy", "python3", "-c", scrub, str(png_path)], check=True)
    cmd = [
        UV_BIN,
        "run",
        "--with",
        "pillow",
        "--with",
        "numpy",
        str(POSTPASS_SCRIPT),
        str(png_path),
        str(webp_path),
        mode,
        str(scale),
    ]
    subprocess.run(cmd, check=True)
    kb = webp_path.stat().st_size / 1024.0
    print(f"[render_cutaway] Post-passed {webp_path.name} ({kb:.1f} KB, mode={mode})", flush=True)


def check_size(png_path: pathlib.Path, size: Tuple[int, int]) -> None:
    """The app places a plate by its crop, so a pixel more or less would shift it."""
    img = bpy.data.images.load(str(png_path))
    got = tuple(img.size)
    bpy.data.images.remove(img)
    if got != tuple(size):
        raise RuntimeError(f"{png_path.name} is {got}, expected {size}")


def render_and_postpass(
    plate_name: str,
    mode: str,
    visible: Iterable[str],
    holdout: Iterable[str] = (),
    indirect_only: Iterable[str] = (),
    film_transparent: bool = True,
) -> None:
    t0 = time.time()
    set_pass_visibility(
        visible=visible,
        holdout=holdout,
        indirect_only=indirect_only,
        film_transparent=film_transparent,
    )
    png_path = TMP_PNG_DIR / f"{plate_name}.png"
    webp_path = OUT_PROPS_DIR / f"{plate_name}.webp"
    size, scale = coords.frame_plate(plate_name.removeprefix("cutaway_"))
    bpy.context.scene.render.filepath = str(png_path)
    bpy.ops.render.render(write_still=True)
    print(f"[render_cutaway] Rendered {plate_name}.png in {time.time() - t0:.1f}s", flush=True)
    check_size(png_path, size)
    run_postpass(png_path, webp_path, mode, scale)


# ---------------------------------------------------------------------------
# Main Pipeline
# ---------------------------------------------------------------------------
def run_pipeline() -> None:
    t_start = time.time()
    OUT_3D_DIR.mkdir(parents=True, exist_ok=True)
    OUT_PROPS_DIR.mkdir(parents=True, exist_ok=True)
    TMP_PNG_DIR.mkdir(parents=True, exist_ok=True)

    clear_scene_safely()

    import shell
    import loom_floor

    importlib.reload(coords)
    importlib.reload(es)
    importlib.reload(shell)
    importlib.reload(loom_floor)

    print("[render_cutaway] Building RH_Shell & RH_LiftCage...", flush=True)
    shell.build_shell()
    print("[render_cutaway] Building RH_Floor_Z0 (Looms)...", flush=True)
    loom_floor.build_loom_floor()

    # Populate default showcase slots: B1 in Slot 1 (Z=-3.4), B2 shifted into Slot 2 (Z=-6.8)
    print("[render_cutaway] Populating B1 (Slot 1) and B2 (Slot 2)...", flush=True)
    build_basement_into_collection(BASEMENT_SPECS[0][1], BASEMENT_SPECS[0][2], coords.COLL_Z1, z_shift=0.0)
    build_basement_into_collection(BASEMENT_SPECS[1][1], BASEMENT_SPECS[1][2], coords.COLL_Z2, z_shift=-coords.FLOOR_HEIGHT)

    # Orthographic camera + Copperplate Engraving Cycles/Freestyle + Daylight rig
    rig_coll = coords.get_or_create_collection(coords.COLL_RIG, clear=True)
    cam_obj = coords.setup_cutaway_camera(rig_coll)
    samples = int(os.environ.get("RH_SAMPLES", "40"))
    es.configure_engraving_cycles(
        samples=samples,
        res_x=coords.RENDER_WIDTH,
        res_y=coords.RENDER_HEIGHT,
        transparent=False,
        freestyle_thickness=1.25,
    )
    es.setup_engraving_world(transparent=False)
    es.setup_engraving_daylight(rig_coll, is_cutaway=True)

    # Save showcase .blend & export exact orthographic anchors
    set_pass_visibility(
        visible=(coords.COLL_SHELL, coords.COLL_LIFT, coords.COLL_Z0, coords.COLL_Z1, coords.COLL_Z2),
        film_transparent=False,
    )
    blend_path = OUT_3D_DIR / "redhook_cutaway.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print(f"[render_cutaway] Saved {blend_path}", flush=True)

    export_anchors(bpy.context.scene, cam_obj, OUT_3D_DIR / "cutaway_anchors.json")

    if os.environ.get("RH_SKIP_RENDER") == "1":
        print("[render_cutaway] RH_SKIP_RENDER=1; done.", flush=True)
        return

    only_raw = os.environ.get("RH_ONLY", "").strip()
    only_set: Optional[set[str]] = (
        {s.strip().removeprefix("cutaway_") for s in only_raw.split(",") if s.strip()}
        if only_raw
        else None
    )

    def want(short_key: str) -> bool:
        return only_set is None or short_key in only_set

    # 1. Opaque showcase cutaway_full (Z0 + B1 + B2)
    if want("full"):
        render_and_postpass(
            "cutaway_full",
            mode="cutaway_opaque",
            visible=(coords.COLL_SHELL, coords.COLL_LIFT, coords.COLL_Z0, coords.COLL_Z1, coords.COLL_Z2),
            film_transparent=False,
        )

    # 2. Transparent shell, Floor 1 (Z0), and Lift Cage
    if want("shell"):
        render_and_postpass(
            "cutaway_shell",
            mode="cutaway_alpha",
            visible=(coords.COLL_SHELL,),
            indirect_only=(coords.COLL_Z0, coords.COLL_Z1, coords.COLL_Z2, coords.COLL_LIFT),
            film_transparent=True,
        )
    if want("z0"):
        render_and_postpass(
            "cutaway_z0",
            mode="cutaway_alpha",
            visible=(coords.COLL_Z0,),
            holdout=(coords.COLL_SHELL,),
            indirect_only=(coords.COLL_Z1, coords.COLL_Z2, coords.COLL_LIFT),
            film_transparent=True,
        )
    if want("lift"):
        render_and_postpass(
            "cutaway_lift",
            mode="cutaway_alpha",
            visible=(coords.COLL_LIFT,),
            indirect_only=(coords.COLL_SHELL, coords.COLL_Z0, coords.COLL_Z1, coords.COLL_Z2),
            film_transparent=True,
        )

    # 3. All 10 unique Red Hook Dungeon Basements (b01..b10) at Slot 1 with RH_Shell holdout
    for tag, mod_name, fn_name in BASEMENT_SPECS:
        if not want(tag):
            continue
        print(f"[render_cutaway] Building basement {tag} ({mod_name}.{fn_name}) at Slot 1...", flush=True)
        build_basement_into_collection(mod_name, fn_name, coords.COLL_Z1, z_shift=0.0)
        render_and_postpass(
            f"cutaway_{tag}",
            mode="cutaway_alpha",
            visible=(coords.COLL_Z1,),
            holdout=(coords.COLL_SHELL,),
            indirect_only=(coords.COLL_Z0, coords.COLL_LIFT),
            film_transparent=True,
        )

    # Restore B1 in Slot 1 before final .blend save
    if only_set is None:
        build_basement_into_collection(BASEMENT_SPECS[0][1], BASEMENT_SPECS[0][2], coords.COLL_Z1, z_shift=0.0)
        set_pass_visibility(
            visible=(coords.COLL_SHELL, coords.COLL_LIFT, coords.COLL_Z0, coords.COLL_Z1, coords.COLL_Z2),
            film_transparent=False,
        )
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    print(f"[render_cutaway] Completed all requested plates in {time.time() - t_start:.1f}s!", flush=True)


if __name__ == "__main__":
    run_pipeline()
