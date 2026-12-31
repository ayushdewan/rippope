"""Master Blender 5.3.1 assembly, Copperplate Engraving Cycles+Freestyle render,
camera projection, and post-pass pipeline for the Full-Bleed Engraved Victorian
London City Panorama.

Run headless via Blender CLI, from the root of the repository:
    /Applications/Blender.app/Contents/MacOS/Blender --background \
        --python tools/blender/render_london.py

Optional environment variables:
    LDN_SAMPLES=48         Cycles render samples (default: 48; use 24 for quick lookdev)
    LDN_FREESTYLE=1.10     Freestyle sepia ink thickness in px (default: 1.10)
    LDN_SKIP_RENDER=1      Build victorian_london.blend + london_anchors.json without rendering
    LDN_COPY_PNG=<path>    Optional destination path to copy the final engraved PNG

CRITICAL RULES:
- NEVER calls `read_factory_settings()`.
- NEVER overwrites `resources/3d/redhook_cutaway.blend` or `resources/props/cutaway_*.webp`.
"""

from __future__ import annotations

import importlib
import json
import math
import os
import pathlib
import shutil
import subprocess
import sys
import time
from typing import Dict, List, Tuple

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

THIS_DIR = pathlib.Path(__file__).resolve().parent
LONDON_DIR = THIS_DIR / "london"
REPO_ROOT = THIS_DIR.parent.parent
OUT_3D_DIR = REPO_ROOT / "resources" / "3d"
OUT_PROPS_DIR = REPO_ROOT / "resources" / "props"
TMP_PNG_DIR = OUT_3D_DIR / "_renders_london_tmp"
POSTPASS_SCRIPT = THIS_DIR / "engraving_postpass.py"
# Blender does not get the shell's PATH when it is started from the Finder.
UV_BIN = shutil.which("uv") or str(pathlib.Path.home() / ".local" / "bin" / "uv")

if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))
if str(LONDON_DIR) not in sys.path:
    sys.path.insert(0, str(LONDON_DIR))

import london_coords as lc  # noqa: E402
import engraving_style as es  # noqa: E402


# ---------------------------------------------------------------------------
# Camera Parameters (synced directly to london_coords panoramic engraving shot)
# ---------------------------------------------------------------------------
def _cam_params():
    lens = float(os.environ.get("LDN_CAM_LENS", str(lc.CAM_LENS)))
    dist = float(os.environ.get("LDN_CAM_DIST", str(lc.CAM_DISTANCE)))
    az = float(os.environ.get("LDN_CAM_AZ", str(lc.CAM_AZ_DEG)))
    el = float(os.environ.get("LDN_CAM_EL", str(lc.CAM_EL_DEG)))
    target = (
        float(os.environ.get("LDN_TARGET_X", str(lc.CAM_TARGET[0]))),
        float(os.environ.get("LDN_TARGET_Y", str(lc.CAM_TARGET[1]))),
        float(os.environ.get("LDN_TARGET_Z", str(lc.CAM_TARGET[2]))),
    )
    az_r, el_r = math.radians(az), math.radians(el)
    horiz = dist * math.cos(el_r)
    loc = (
        target[0] + horiz * math.sin(az_r),
        target[1] - horiz * math.cos(az_r),
        target[2] + dist * math.sin(el_r),
    )
    return lens, dist, az, el, target, loc


# ---------------------------------------------------------------------------
# Safe scene clearing (NEVER call read_factory_settings!)
# ---------------------------------------------------------------------------
def clear_scene_safely() -> None:
    """Remove all objects, child collections, and orphaned datablocks safely."""
    scene = bpy.context.scene

    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    for coll in list(bpy.data.collections):
        bpy.data.collections.remove(coll)

    for datablock_group in (
        bpy.data.meshes,
        bpy.data.lights,
        bpy.data.cameras,
        bpy.data.materials,
        bpy.data.curves,
        bpy.data.images,
    ):
        for item in list(datablock_group):
            if item.users == 0:
                datablock_group.remove(item)

    scene.camera = None


def aim_object_at(obj, target: Tuple[float, float, float]) -> None:
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def setup_camera(rig_coll) -> bpy.types.Object:
    lens, _dist, _az, _el, target, loc = _cam_params()
    cam_data = bpy.data.cameras.new("LDN_EngravingCam")
    cam_data.type = "PERSP"
    cam_data.lens = lens
    cam_data.sensor_width = lc.CAM_SENSOR_MM
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.clip_start = 0.5
    cam_data.clip_end = 400.0

    cam_obj = bpy.data.objects.new("LDN_EngravingCam", cam_data)
    cam_obj.location = Vector(loc)
    aim_object_at(cam_obj, target)
    lc.link_only(cam_obj, rig_coll)

    bpy.context.scene.camera = cam_obj
    return cam_obj


# ---------------------------------------------------------------------------
# Camera Projection -> resources/3d/london_anchors.json
# ---------------------------------------------------------------------------
def project_point(scene, cam_obj, pt: Tuple[float, float, float]) -> Tuple[float, float, float]:
    """Project a 3D world point to normalized top-left UI screen (u, v, depth)."""
    co = world_to_camera_view(scene, cam_obj, Vector(pt))
    u = round(float(co.x), 5)
    v = round(float(1.0 - co.y), 5)  # flip Blender bottom-up Y to top-down UI V
    z = round(float(co.z), 4)
    return (u, v, z)


def export_anchors(scene, cam_obj, out_path: pathlib.Path) -> dict:
    lens, dist, az, el, target, loc = _cam_params()
    districts_payload = []
    beacon_uv_by_ch: Dict[int, List[float]] = {}
    base_uv_by_ch: Dict[int, List[float]] = {}

    for ch in sorted(lc.MAP_DISTRICTS.keys()):
        spec = lc.MAP_DISTRICTS[ch]
        beacon_3d = (spec.x, spec.y, spec.beacon_z)
        base_3d = (spec.x, spec.y, lc.GROUND_Z + 0.12)

        bu, bv, bz = project_point(scene, cam_obj, beacon_3d)
        gu, gv, _gz = project_point(scene, cam_obj, base_3d)

        beacon_uv_by_ch[ch] = [bu, bv]
        base_uv_by_ch[ch] = [gu, gv]

        districts_payload.append(
            {
                "chapter": ch,
                "title": spec.title,
                "hue": spec.hue_hex,
                "collection": spec.collection_name,
                "world_base": [round(spec.x, 3), round(spec.y, 3), round(lc.GROUND_Z, 3)],
                "world_beacon": [round(spec.x, 3), round(spec.y, 3), round(spec.beacon_z, 3)],
                "uv": [bu, bv],
                "base_uv": [gu, gv],
                "depth": bz,
            }
        )

    ax, ay, az_top = lc.ARENA
    arena_payload = {
        "title": "Royal Duelling Amphitheatre",
        "world_base": [ax, ay, round(lc.GROUND_Z, 3)],
        "uv": list(project_point(scene, cam_obj, lc.ARENA)[:2]),
        "base_uv": list(project_point(scene, cam_obj, (ax, ay, lc.GROUND_Z + 0.12))[:2]),
    }

    roads_payload = []
    for from_ch, to_ch in lc.PROGRESSION_ROADS:
        roads_payload.append(
            {
                "from": from_ch,
                "to": to_ch,
                "from_uv": beacon_uv_by_ch[from_ch],
                "to_uv": beacon_uv_by_ch[to_ch],
                "from_base_uv": base_uv_by_ch[from_ch],
                "to_base_uv": base_uv_by_ch[to_ch],
            }
        )

    bridges_payload = {}
    for bname, (bx, by, _) in lc.BRIDGES.items():
        u, v, z = project_point(scene, cam_obj, (bx, by, 0.35))
        bridges_payload[bname] = {
            "world": [round(bx, 3), round(by, 3), 0.35],
            "uv": [u, v],
            "depth": z,
        }

    # District-span projected bounds
    all_pts = [(s.x, s.y, s.beacon_z) for s in lc.MAP_DISTRICTS.values()] + [
        (s.x, s.y, lc.GROUND_Z) for s in lc.MAP_DISTRICTS.values()
    ]
    proj_env = [project_point(scene, cam_obj, p) for p in all_pts]
    bounds_uv = {
        "u_min": min(p[0] for p in proj_env),
        "u_max": max(p[0] for p in proj_env),
        "v_min": min(p[1] for p in proj_env),
        "v_max": max(p[1] for p in proj_env),
    }

    payload = {
        "width": lc.RES_X,
        "height": lc.RES_Y,
        "aspect": lc.RENDER_ASPECT,
        "style": "hand_colored_copperplate_engraving",
        "camera": {
            "location": [round(c, 4) for c in loc],
            "target": [round(c, 4) for c in target],
            "lens_mm": lens,
            "sensor_mm": lc.CAM_SENSOR_MM,
            "distance": dist,
            "azimuth_deg": az,
            "elevation_deg": el,
        },
        "bounds_uv": bounds_uv,
        "districts": districts_payload,
        "arena": arena_payload,
        "roads": roads_payload,
        "bridges": bridges_payload,
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"[render_london] Wrote anchors JSON: {out_path}")
    print(f"[render_london] District span bounds UV: {bounds_uv}")
    for d in districts_payload:
        print(f"  ch {d['chapter']:2d} {d['title']:30s}: beacon_uv={d['uv']} base_uv={d['base_uv']}")
    return payload


# ---------------------------------------------------------------------------
# Diagnostics, Engraving Post-Pass & PNG -> WebP conversion
# ---------------------------------------------------------------------------
def print_collection_diagnostics() -> None:
    expected = (
        lc.COLL_BASE,
        lc.COLL_FABRIC,
        lc.COLL_REDHOOK,
        lc.COLL_CLOCK_MILLS,
        lc.COLL_RAIL_GLASS,
        lc.COLL_OBS_MINT,
        lc.COLL_CONS_VAULTS,
        lc.COLL_PRESS_TEL,
        lc.COLL_FOUNDRY_ATMOS,
    )
    print("[render_london] Collection diagnostics:")
    total_objs = 0
    for cname in expected:
        coll = bpy.data.collections.get(cname)
        if coll is None:
            print(f"  {cname:20s}: MISSING")
            continue
        xs, ys, zs = [], [], []
        for obj in coll.objects:
            if obj.type == "MESH":
                for corner in obj.bound_box:
                    w = obj.matrix_world @ Vector(corner)
                    xs.append(w.x)
                    ys.append(w.y)
                    zs.append(w.z)
        total_objs += len(coll.objects)
        if zs:
            print(
                f"  {cname:20s}: {len(coll.objects):4d} objs | "
                f"X=[{min(xs):6.2f},{max(xs):6.2f}] "
                f"Y=[{min(ys):6.2f},{max(ys):6.2f}] "
                f"Z=[{min(zs):5.2f},{max(zs):5.2f}]"
            )
        else:
            print(f"  {cname:20s}: {len(coll.objects):4d} objs (no mesh bounds)")
    print(f"[render_london] Total scene objects: {total_objs}")


def run_engraving_postpass(raw_png: pathlib.Path, engraved_png: pathlib.Path, scale: float) -> None:
    """Apply laid-paper grain, copperplate sky-hatching/clouds, Thames ripples & border."""
    cmd = [
        UV_BIN,
        "run",
        "--with",
        "pillow",
        "--with",
        "numpy",
        str(POSTPASS_SCRIPT),
        str(raw_png),
        str(engraved_png),
        "london",
        str(scale),
    ]
    print(f"[render_london] Running copperplate engraving post-pass -> {engraved_png.name}...")
    subprocess.run(cmd, check=True)


def convert_png_to_webp(png_path: pathlib.Path, webp_path: pathlib.Path) -> None:
    """Convert engraved PNG to crisp WebP (Pillow quality=92, method=6)."""
    webp_path.parent.mkdir(parents=True, exist_ok=True)
    converter = (
        "import sys; from PIL import Image; "
        "Image.open(sys.argv[1]).convert('RGB').save(sys.argv[2], format='WEBP', quality=92, method=6)"
    )
    cmd = [UV_BIN, "run", "--with", "pillow", "python3", "-c", converter, str(png_path), str(webp_path)]
    subprocess.run(cmd, check=True)
    kb = webp_path.stat().st_size / 1024.0
    print(f"[render_london] Wrote {webp_path} ({kb:.1f} KB)")


# ---------------------------------------------------------------------------
# Main Pipeline
# ---------------------------------------------------------------------------
BUILDER_SPECS: List[Tuple[str, str]] = [
    ("city_base", "build_city_base"),
    ("city_fabric", "build_city_fabric"),
    ("redhook_mini", "build_redhook_mini"),
    ("clockworks_mills", "build_clockworks_mills"),
    ("railworks_glass", "build_railworks_glass"),
    ("observatory_mint", "build_observatory_mint"),
    ("conservatory_vaults", "build_conservatory_vaults"),
    ("press_telegraph", "build_press_telegraph"),
    ("foundry_atmosphere", "build_foundry_atmosphere"),
    ("amphitheatre", "build_amphitheatre"),
]


def run_pipeline() -> None:
    t0 = time.time()
    OUT_3D_DIR.mkdir(parents=True, exist_ok=True)
    OUT_PROPS_DIR.mkdir(parents=True, exist_ok=True)
    TMP_PNG_DIR.mkdir(parents=True, exist_ok=True)

    clear_scene_safely()
    importlib.reload(lc)
    importlib.reload(es)

    # Execute all Victorian London modules sequentially
    for mod_name, fn_name in BUILDER_SPECS:
        m_t0 = time.time()
        mod = importlib.import_module(mod_name)
        importlib.reload(mod)
        builder = getattr(mod, fn_name)
        print(f"[render_london] Running {mod_name}.{fn_name}()...")
        builder()
        print(f"[render_london] Finished {mod_name}.{fn_name}() in {time.time() - m_t0:.2f}s")

    bpy.context.view_layer.update()
    print_collection_diagnostics()

    rig_coll = lc.get_or_create_collection(lc.COLL_RIG, clear=True)
    cam_obj = setup_camera(rig_coll)

    samples = int(os.environ.get("LDN_SAMPLES", "48"))
    fs_thick = float(os.environ.get("LDN_FREESTYLE", "1.10"))

    # Large enough to stay sharp when the app's camera moves in on a district.
    width = int(os.environ.get("LDN_WIDTH", "2880"))
    ink = (width / lc.RES_X) ** 0.6
    es.configure_engraving_cycles(
        samples=samples,
        res_x=width,
        res_y=round(width / lc.RENDER_ASPECT),
        transparent=False,
        freestyle_thickness=fs_thick * ink,
    )
    es.setup_engraving_world(transparent=False)
    es.setup_engraving_daylight(rig_coll, is_cutaway=False)

    # Ensure every collection is visible in render
    for lc_child in bpy.context.view_layer.layer_collection.children:
        lc_child.exclude = False
        lc_child.holdout = False
        lc_child.indirect_only = False

    blend_path = OUT_3D_DIR / "victorian_london.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print(f"[render_london] Saved {blend_path}")

    anchors_path = OUT_3D_DIR / "london_anchors.json"
    export_anchors(bpy.context.scene, cam_obj, anchors_path)

    if os.environ.get("LDN_SKIP_RENDER") == "1":
        print("[render_london] LDN_SKIP_RENDER=1 set; skipping Cycles render.")
        return

    raw_png = TMP_PNG_DIR / "london_atlas_raw.png"
    engraved_png = TMP_PNG_DIR / "london_atlas_engraved.png"

    r_t0 = time.time()
    bpy.context.scene.render.filepath = str(raw_png)
    bpy.ops.render.render(write_still=True)
    print(f"[render_london] Rendered raw Cycles+Freestyle PNG in {time.time() - r_t0:.1f}s")

    run_engraving_postpass(raw_png, engraved_png, ink)

    webp_path = OUT_PROPS_DIR / "london_atlas.webp"
    convert_png_to_webp(engraved_png, webp_path)

    copy_png = os.environ.get("LDN_COPY_PNG")
    if copy_png:
        dst = pathlib.Path(copy_png)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(engraved_png, dst)
        print(f"[render_london] Copied engraved PNG screenshot to {dst}")

    print(f"[render_london] All done in {time.time() - t0:.1f}s!")


if __name__ == "__main__":
    run_pipeline()
