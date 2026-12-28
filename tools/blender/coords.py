"""Canonical 3D Orthographic Architectural Section Cutaway Coordinate Contract.

All coordinates are in Blender 5.3.1 meters (right-handed, Z up):
  - X in [-6.0, 6.0]:  exterior masonry envelope left (-X) to right (+X).
  - Interior Slot 1 bay bounds:
      SLOT1_X_MIN = -5.4, SLOT1_X_MAX = 5.4   (10.8 m interior bay width)
      SLOT1_Y_MIN = -2.0, SLOT1_Y_MAX = 2.2   ( 4.2 m open cutaway depth)
      SLOT1_Z_FLOOR = -3.4, SLOT1_Z_CEIL = -0.35 (3.05 m clear headroom)
  - Orthographic section camera (`CAM_TYPE = "ORTHO"`, `CAM_ORTHO_SCALE = 22.0`):
      Translating any floor layer vertically by `-FLOOR_HEIGHT` (`-3.4` m)
      produces an EXACT constant normalized screen vertical shift `SLOT_DV`
      across Slot 0 (`Z = 0.0`), Slot 1 (`Z = -3.4`), and Slot 2 (`Z = -6.8`)!
      Frames the full `Z in [-7.35, +5.60]` architectural section including
      tall domes/spires (Big Ben, Thames Citadel) while keeping `X in [-6, 6]`
      inside `u in [0.22, 0.78]` clear of the left Z-Elevator & right Folio HUD.
      This guarantees all 10 unique Red Hook Dungeon Basements (`b01..b10`) AND
      all 12 Victorian London District Cutaways (`ch01..ch12`) share one exact
      orthographic pixel anchor grid.

Safe to import from plain Python 3 (for syntax checks and tooling) as well as
inside Blender (`bpy`).
"""

from __future__ import annotations

import math
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Collection names (owned across shell.py, loom_floor.py, basement modules)
# ---------------------------------------------------------------------------
COLL_SHELL = "RH_Shell"
COLL_LIFT = "RH_LiftCage"
COLL_Z0 = "RH_Floor_Z0"
COLL_Z1 = "RH_Basement_Z1"
COLL_Z2 = "RH_Vault_Z2"
COLL_RIG = "RH_CameraAndLights"

# ---------------------------------------------------------------------------
# Exterior Building Envelope & Interior Slot 1 Bay Bounds (Blender meters)
# ---------------------------------------------------------------------------
X_MIN = -6.0
X_MAX = 6.0
Y_MIN = -2.4   # Open architectural section cutaway plane on -Y
Y_MAX = 2.6    # Solid back masonry wall on +Y

WIDTH_X = X_MAX - X_MIN   # 12.0 m
DEPTH_Y = Y_MAX - Y_MIN   #  5.0 m

WALL_THICKNESS = 0.45
RIGHT_PILASTER_Y_MIN = 1.45

# Exact interior bay bounds for Slot 1 (shared by all 10 Red Hook basements
# b01..b10 AND all 12 Victorian London district cutaways ch01..ch12!)
SLOT1_X_MIN = -5.4
SLOT1_X_MAX = 5.4
SLOT1_Y_MIN = -2.0
SLOT1_Y_MAX = 2.2
SLOT1_Z_FLOOR = -3.4
SLOT1_Z_CEIL = -0.35

# ---------------------------------------------------------------------------
# Vertical Z Levels & Exact Constant Floor Pitch
# ---------------------------------------------------------------------------
FLOOR_HEIGHT = 3.4          # Exact vertical pitch between stacked cutaway slots
SLAB_HEIGHT = FLOOR_HEIGHT  # Legacy alias kept for compatibility
SLAB_THICKNESS = 0.35       # Structural slab occupies [Z - SLAB_THICKNESS, Z]
CLEAR_HEADROOM = FLOOR_HEIGHT - SLAB_THICKNESS  # 3.05 m

Z0 = 0.0                    # Slot 0: Ground / Factory Floor (Red Hook Syntax Looms)
Z1 = -FLOOR_HEIGHT          # Slot 1: -3.4 m (Active Dungeon Basement / District Bay)
Z2 = -2.0 * FLOOR_HEIGHT    # Slot 2: -6.8 m (Lower Dungeon Basement / Deep Bay)
FLOOR_ZS: Tuple[float, float, float] = (Z0, Z1, Z2)

EAVES_Z = 2.65              # Top of brick walls / roof truss bearing
ROOF_PEAK_Z = 3.30          # Sawtooth skylight ridge peak (fits cleanly in ortho frame)
SMOKESTACK_XY: Tuple[float, float] = (4.85, 1.95)
SMOKESTACK_TOP_Z = 3.95     # Victorian tapered brick smokestack crown
FOUNDATION_Z = -7.35        # Subterranean masonry plinth bottom

# ---------------------------------------------------------------------------
# Freight Elevator Shaft & Lift Cage (left cutaway bay edge)
# ---------------------------------------------------------------------------
ELEVATOR_XY: Tuple[float, float] = (-5.75, -1.25)
ELEVATOR_SIZE: Tuple[float, float] = (1.05, 1.05)  # (width_x, depth_y)
ELEVATOR_Z_MIN = Z2         # -6.8
ELEVATOR_Z_MAX = 2.95       # Shaft top beneath wheelhouse
ELEVATOR_CAGE_HEIGHT = 2.35
ELEVATOR_ANCHOR_Z_OFFSET = 1.15

ELEVATOR_ANCHORS_3D: Dict[int, Tuple[float, float, float]] = {
    0: (ELEVATOR_XY[0], ELEVATOR_XY[1], Z0 + ELEVATOR_ANCHOR_Z_OFFSET),
    1: (ELEVATOR_XY[0], ELEVATOR_XY[1], Z1 + ELEVATOR_ANCHOR_Z_OFFSET),
    2: (ELEVATOR_XY[0], ELEVATOR_XY[1], Z2 + ELEVATOR_ANCHOR_Z_OFFSET),
}

# ---------------------------------------------------------------------------
# 8 Room Alcoves per Floor (inside SLOT1_X/Y bounds)
# Rooms 0..3: back row  (y = +1.15), left-to-right x = [-3.6, -1.2, 1.2, 3.6]
# Rooms 4..7: front row (y = -0.95), right-to-left x = [3.6, 1.2, -1.2, -3.6]
# ---------------------------------------------------------------------------
ROW_BACK_Y = 1.15
ROW_FRONT_Y = -0.95
STATION_XS: Tuple[float, float, float, float] = (-3.6, -1.2, 1.2, 3.6)
STATION_RADIUS = 0.80
ROOM_MARKER_Z_OFFSET = 0.85  # Projected interactive hotspot height above floor Z

ROOM_XY: List[Tuple[float, float]] = [
    (-3.6, ROW_BACK_Y),   # Room 0 (back-left)
    (-1.2, ROW_BACK_Y),   # Room 1
    ( 1.2, ROW_BACK_Y),   # Room 2
    ( 3.6, ROW_BACK_Y),   # Room 3 (back-right)
    ( 3.6, ROW_FRONT_Y),  # Room 4 (front-right)
    ( 1.2, ROW_FRONT_Y),  # Room 5
    (-1.2, ROW_FRONT_Y),  # Room 6
    (-3.6, ROW_FRONT_Y),  # Room 7 (front-left)
]

ROOM_COORDS_Z0: List[Tuple[float, float, float]] = [(x, y, Z0) for x, y in ROOM_XY]
ROOM_COORDS_Z1: List[Tuple[float, float, float]] = [(x, y, Z1) for x, y in ROOM_XY]
ROOM_COORDS_Z2: List[Tuple[float, float, float]] = [(x, y, Z2) for x, y in ROOM_XY]

ROOM_COORDS_BY_DEPTH: Dict[int, List[Tuple[float, float, float]]] = {
    0: ROOM_COORDS_Z0,
    1: ROOM_COORDS_Z1,
    2: ROOM_COORDS_Z2,
}

# Floor tab anchor points (left cutaway edge at each slot's mid-height)
FLOOR_TAB_ANCHORS_3D: Dict[int, Tuple[float, float, float]] = {
    0: (X_MIN - 0.55, Y_MIN, Z0 + 1.30),
    1: (X_MIN - 0.55, Y_MIN, Z1 + 1.30),
    2: (X_MIN - 0.55, Y_MIN, Z2 + 1.30),
}

# Key lantern/hearth anchor points (for subtle atmospheric glow accents)
KEY_LIGHTS_3D: Dict[str, List[Tuple[float, float, float]]] = {
    "gaslamps_z0": [
        (-3.6, 0.10, Z0 + 2.35),
        (-1.2, 0.10, Z0 + 2.35),
        ( 1.2, 0.10, Z0 + 2.35),
        ( 3.6, 0.10, Z0 + 2.35),
    ],
    "furnace_z1": [
        (0.0, SLOT1_Y_MAX - 0.45, Z1 + 1.25),
    ],
    "rift_z2": [
        (0.0, 0.10, Z2 + 0.40),
    ],
    "lift_lantern_z0": [
        (ELEVATOR_XY[0], ELEVATOR_XY[1], Z0 + 1.95),
    ],
}

# ---------------------------------------------------------------------------
# Orthographic Architectural Section Camera (16:10, Exact Constant SLOT_DV)
# ---------------------------------------------------------------------------
RENDER_WIDTH = 1600
RENDER_HEIGHT = 1000
RENDER_ASPECT = RENDER_WIDTH / RENDER_HEIGHT  # 1.6

CAM_TYPE = "ORTHO"
CAM_ORTHO_SCALE = 22.0
CAM_ORTHO_HEIGHT = CAM_ORTHO_SCALE / RENDER_ASPECT  # 13.75 m

# Legacy perspective fields retained for scripts referencing them
CAM_FOCAL_MM = 65.0
CAM_SENSOR_MM = 36.0

CAM_TARGET: Tuple[float, float, float] = (0.0, 0.0, -1.25)
CAM_DISTANCE = 42.0
CAM_AZIMUTH_DEG = 6.0     # Slight 3/4 architectural section angle revealing bay depth
CAM_ELEVATION_DEG = 13.0  # Clear view of floor planks & back/front room rows

# EXACT constant normalized screen-space vertical step (v down) per -FLOOR_HEIGHT shift!
SLOT_DV: float = (FLOOR_HEIGHT * math.cos(math.radians(CAM_ELEVATION_DEG))) / CAM_ORTHO_HEIGHT


# Part of the whole frame (u, v, width, height) that each finished plate keeps, and how many pixels wide the
# whole frame is rendered. `cutaway_crop` in `app/rippope/map/cutaway_anchors.blood` holds the same crops.
CROPS = {
    "building": (0.15, 0.0, 0.80, 1.0),
    "z0": (0.22, 0.16, 0.57, 0.32),
    "lift": (0.19, 0.16, 0.10, 0.32),
    "basement": (0.22, 0.42, 0.57, 0.30),
}
FRAME_WIDTHS = {"building": 2560, "z0": 3600, "lift": 3600, "basement": 3600}


def plate_kind(name: str):
    """Which crop the plate `cutaway_<name>` has, or None if it keeps the whole 1600x1000 frame."""
    if name in ("shell", "arena") or name.startswith("ch"):
        return "building"
    if name in ("z0", "lift"):
        return name
    return "basement" if name[0] == "b" and name[1:].isdigit() else None


def frame_plate(name: str, thickness: float = 1.25):
    """Set the render size, crop and ink width for plate `cutaway_<name>`.

    Returns the pixel size the finished plate must have, and the scale for the post-pass's hatching.
    """
    import bpy
    import engraving_style as es

    kind = plate_kind(name)
    r = bpy.context.scene.render
    w = FRAME_WIDTHS.get(kind, RENDER_WIDTH)
    h = round(w / RENDER_ASPECT)
    ink = (w / RENDER_WIDTH) ** 0.6
    r.resolution_x, r.resolution_y = w, h
    es.set_ink_thickness(thickness * ink)
    r.use_border = r.use_crop_to_border = kind is not None
    if kind is None:
        return (w, h), ink
    u, v, cw, ch = CROPS[kind]
    x0, y0, pw, ph = round(u * w), round(v * h), round(cw * w), round(ch * h)
    # A quarter pixel in, so that rounding down inside Blender lands on the pixel meant.
    r.border_min_x, r.border_max_x = (x0 + 0.25) / w, min(1.0, (x0 + pw + 0.25) / w)
    r.border_min_y, r.border_max_y = max(0.0, (h - y0 - ph + 0.25) / h) if y0 + ph < h else 0.0, min(1.0, (h - y0 + 0.25) / h)
    return (pw, ph), ink


def compute_camera_location() -> Tuple[float, float, float]:
    """Return world-space (x, y, z) camera position for the orthographic section."""
    az = math.radians(CAM_AZIMUTH_DEG)
    el = math.radians(CAM_ELEVATION_DEG)
    horiz = CAM_DISTANCE * math.cos(el)
    cx = CAM_TARGET[0] + horiz * math.sin(az)
    cy = CAM_TARGET[1] - horiz * math.cos(az)
    cz = CAM_TARGET[2] + CAM_DISTANCE * math.sin(el)
    return (cx, cy, cz)


CAM_LOCATION: Tuple[float, float, float] = compute_camera_location()


def project_ortho_to_uv(x: float, y: float, z: float) -> Tuple[float, float]:
    """Project a 3D world point to normalized screen-space (u, v) in [0, 1]^2 (v down).

    Exact analytical match to Blender's `ORTHO` camera (`ortho_scale=CAM_ORTHO_SCALE`,
    `sensor_fit='HORIZONTAL'`, `1600x1000`) tracked to `CAM_TARGET`.
    """
    cx, cy, cz = CAM_LOCATION
    tx, ty, tz = CAM_TARGET

    fx, fy, fz = tx - cx, ty - cy, tz - cz
    f_len = math.sqrt(fx * fx + fy * fy + fz * fz) or 1.0
    fx, fy, fz = fx / f_len, fy / f_len, fz / f_len

    rx, ry, rz = fy, -fx, 0.0
    r_len = math.hypot(rx, ry) or 1.0
    rx, ry = rx / r_len, ry / r_len

    ux = ry * fz - rz * fy
    uy = rz * fx - rx * fz
    uz = rx * fy - ry * fx

    px, py, pz = x - cx, y - cy, z - cz
    cam_x = px * rx + py * ry + pz * rz
    cam_y = px * ux + py * uy + pz * uz

    u = 0.5 + cam_x / CAM_ORTHO_SCALE
    v = 0.5 - cam_y / CAM_ORTHO_HEIGHT
    return (u, v)


def setup_cutaway_camera(rig_coll):
    """Create and activate the canonical orthographic `RH_CutawayCam` in Blender."""
    import bpy
    from mathutils import Vector

    cam_data = bpy.data.cameras.new("RH_CutawayCam")
    cam_data.type = CAM_TYPE
    cam_data.ortho_scale = CAM_ORTHO_SCALE
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.clip_start = 0.5
    cam_data.clip_end = 250.0

    cam_obj = bpy.data.objects.new("RH_CutawayCam", cam_data)
    cam_obj.location = Vector(CAM_LOCATION)
    direction = Vector(CAM_TARGET) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    link_only(cam_obj, rig_coll)

    bpy.context.scene.camera = cam_obj
    bpy.context.view_layer.update()
    return cam_obj


# ---------------------------------------------------------------------------
# Shared Blender collection helpers (lazy bpy import so plain python3 stays happy)
# ---------------------------------------------------------------------------
def get_or_create_collection(name: str, clear: bool = True):
    """Get or create a top-level Blender collection linked to the active scene."""
    import bpy

    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(coll)
    else:
        if coll.name not in bpy.context.scene.collection.children:
            bpy.context.scene.collection.children.link(coll)
        if clear:
            for obj in list(coll.objects):
                bpy.data.objects.remove(obj, do_unlink=True)
    return coll


def link_only(obj, coll) -> None:
    """Ensure `obj` is linked exclusively to `coll`."""
    for existing in list(obj.users_collection):
        existing.objects.unlink(obj)
    coll.objects.link(obj)
