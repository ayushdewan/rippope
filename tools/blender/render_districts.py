"""Master Blender 5.3.1 Orthographic Renderer for all 12 Victorian London District Cutaways.

Renders `resources/props/cutaway_ch01.webp` .. `resources/props/cutaway_ch12.webp`,
and `cutaway_arena.webp`, the duelling amphitheatre, with its `resources/3d/arena_anchors.json`
(transparent RGBA, 36 samples + Freestyle sepia ink `1.25px` + `engraving_postpass.py cutaway_alpha`)
using the exact same orthographic camera (`coords.setup_cutaway_camera`) as Red Hook so
all 24 room anchors (8 per bay x 3 bays) and elevator lift stops align pixel-for-pixel!

Run headless via Blender CLI, from the root of the repository:
    /Applications/Blender.app/Contents/MacOS/Blender --background \
        --python tools/blender/render_districts.py

Optional environment variables:
    DIST_SAMPLES=36         Cycles render samples per district (default: 36)
    DIST_CHAPTERS=1,2,arena Comma-separated subset of 1..12 and `arena` to render (default: all of them)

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
from typing import List

import bpy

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
import render_cutaway  # noqa: E402
from district_cutaways import DISTRICT_CUTAWAYS, cutaway_spec  # noqa: E402


def clear_scene_safely() -> None:
    """Safely clear scene objects, collections, and unused datablocks without read_factory_settings."""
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


def run_postpass(png_path: pathlib.Path, webp_path: pathlib.Path, scale: float) -> None:
    webp_path.parent.mkdir(parents=True, exist_ok=True)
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
        "cutaway_alpha",
        str(scale),
    ]
    subprocess.run(cmd, check=True)
    kb = webp_path.stat().st_size / 1024.0
    print(f"[render_districts] Post-passed {webp_path.name} ({kb:.1f} KB)", flush=True)


def export_named_places(name: str, places) -> None:
    """Write where each of the module's `ANCHORS` falls on the finished plate, as fractions from its top left corner."""
    u0, v0, w, h = coords.CROPS[coords.plate_kind(name)]
    out = {}
    for key, point in places.items():
        u, v = coords.project_ortho_to_uv(*point)
        out[key] = [round((u - u0) / w, 4), round((v - v0) / h, 4)]
    path = OUT_3D_DIR / f"{name}_anchors.json"
    path.write_text(json.dumps({"picture": f"cutaway_{name}", "places": out}, indent=1) + "\n")
    print(f"[render_districts] Wrote {path.name} ({len(out)} places)", flush=True)


def render_one_district(name: str, samples: int) -> None:
    """Render plate `cutaway_<name>`, where `name` is `ch01`..`ch12` or `arena`."""
    mod_short, slug, title = cutaway_spec(name)
    t0 = time.time()
    clear_scene_safely()

    importlib.reload(coords)
    importlib.reload(es)

    rig_coll = coords.get_or_create_collection(coords.COLL_RIG, clear=True)
    coords.setup_cutaway_camera(rig_coll)
    es.setup_engraving_world(transparent=True)
    es.setup_engraving_daylight(rig_coll, is_cutaway=True)

    dist_coll = coords.get_or_create_collection(f"District_{name.upper()}_{slug}", clear=True)
    mod = importlib.import_module(f"district_cutaways.{mod_short}")
    importlib.reload(mod)
    mod.build_district_cutaway(dist_coll)
    if hasattr(mod, "ANCHORS"):
        export_named_places(name, mod.ANCHORS)
    es.configure_engraving_cycles(
        samples=samples,
        res_x=coords.RENDER_WIDTH,
        res_y=coords.RENDER_HEIGHT,
        transparent=True,
        freestyle_thickness=1.25,
    )
    bpy.context.view_layer.update()

    n_objs = len(dist_coll.objects)
    print(
        f"[render_districts] Built {name} ({title}, {n_objs} objs) in {time.time() - t0:.1f}s; rendering...",
        flush=True,
    )

    t_ren = time.time()
    plate = f"cutaway_{name}"
    png_path = TMP_PNG_DIR / f"{plate}.png"
    webp_path = OUT_PROPS_DIR / f"{plate}.webp"
    size, scale = coords.frame_plate(name)
    bpy.context.scene.render.filepath = str(png_path)
    bpy.ops.render.render(write_still=True)
    render_cutaway.check_size(png_path, size)
    print(f"[render_districts] Rendered {plate}.png in {time.time() - t_ren:.1f}s", flush=True)
    run_postpass(png_path, webp_path, scale)


def run_pipeline() -> None:
    t_all = time.time()
    TMP_PNG_DIR.mkdir(parents=True, exist_ok=True)
    OUT_PROPS_DIR.mkdir(parents=True, exist_ok=True)

    samples = int(os.environ.get("DIST_SAMPLES", "36"))
    names: List[str] = [f"ch{c:02d}" for c in DISTRICT_CUTAWAYS] + ["arena"]
    wanted = [c.strip() for c in os.environ.get("DIST_CHAPTERS", "").split(",") if c.strip()]
    if wanted:
        names = ["arena" if c == "arena" else f"ch{int(c):02d}" for c in wanted]

    for name in names:
        render_one_district(name, samples=samples)

    print(f"[render_districts] All {len(names)} buildings done in {time.time() - t_all:.1f}s!", flush=True)


if __name__ == "__main__":
    run_pipeline()
