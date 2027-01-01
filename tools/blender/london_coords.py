"""Canonical 3D Coordinate Contract for the Full-Bleed Engraved Victorian London Panorama.

All coordinates are in Blender 5.3.1 meters (right-handed, Z up):
  - Continuous terrain, River Thames, and dense Georgian/Victorian city fabric span:
      CITY_X_MIN = -30.0, CITY_X_MAX = 30.0   (60.0 m East-West continuous expanse)
      CITY_Y_MIN = -20.0, CITY_Y_MAX = 22.0   (42.0 m South-North horizon expanse)
      NO floating plinth edges and NO dark void ever enter the camera frustum!
  - Z = 0.0: Embankment street grade (`PLINTH_Z_TOP`, `GROUND_Z`).
  - Scenic Thames-side copperplate engraving camera (`CAM_EL_DEG = 29.0`,
    `CAM_AZ_DEG = 4.5`, `CAM_LENS = 42.0`, `CAM_DISTANCE = 30.5`):
      * Upper ~13% of the 1600x1000 plate shows warm parchment sky with
        copperplate sky-hatching and billowing clouds.
      * The River Thames is ~3.8 m wide and crosses the middle of the plate at
        `v in [0.49, 0.62]`, busy with shipping. Keep everything within 2.5 m south
        of the south bank LOW (< 0.55 m) so it never hides the water.
      * ALL `MAP_DISTRICTS` `(x, y, beacon_z)` project inside
        `u in [0.18, 0.83], v in [0.22, 0.67]` (clear of the left HUD rail) with
        >= 99 px separation at 1600x1000.

BLENDER 5.3.1 MATERIAL & MESH RULES:
  - Import shared hand-colored engraving shaders from `engraving_style.py`!
  - Principled BSDF sockets: "Base Color", "Metallic", "Roughness",
    "Specular IOR Level", "Coat Weight", "Transmission Weight",
    "Emission Color", "Emission Strength", "Alpha", "Normal".
  - NEVER set `mesh.use_auto_smooth` or use `ShaderNodeTexMusgrave`.

Safe to import from plain Python 3 (for syntax checks and tooling) as well as
inside Blender (`bpy`).
"""

from __future__ import annotations

import math
from typing import Dict, List, NamedTuple, Tuple

# ---------------------------------------------------------------------------
# Full-Bleed Continuous City & Terrain Expanse (Blender meters, Z up)
# ---------------------------------------------------------------------------
CITY_X_MIN = -30.0
CITY_X_MAX = 30.0
CITY_Y_MIN = -20.0
CITY_Y_MAX = 22.0
CITY_WIDTH_X = CITY_X_MAX - CITY_X_MIN   # 60.0 m
CITY_DEPTH_Y = CITY_Y_MAX - CITY_Y_MIN   # 42.0 m

GROUND_Z = 0.0
PLINTH_Z_TOP = GROUND_Z    # Alias kept for compatibility with existing builders
PLINTH_DEPTH = 1.4
PLINTH_Z_BOTTOM = PLINTH_Z_TOP - PLINTH_DEPTH

# River Thames water surface sits recessed inside stone embankments
THAMES_WATER_Z = -0.24
THAMES_BED_Z = -0.50
THAMES_HALF_WIDTH = 1.90   # Broad working Thames (~3.8 m wide), the centerpiece of the plate
EMBANKMENT_TOP_Z = 0.05

# ---------------------------------------------------------------------------
# Winding River Thames Centerline & Bridges
# Extends continuously across the full [-30.0, +30.0] expanse so the river
# enters cleanly off the West edge and widens smoothly off the East edge.
# Minimum clearance from centerline to every district center >= 3.15 m.
# ---------------------------------------------------------------------------
THAMES_POINTS: List[Tuple[float, float]] = [
    (-30.0, -2.60),
    (-23.0, -2.20),
    (-17.0, -1.75),
    (-12.0, -1.30),
    ( -9.0, -1.05),
    ( -7.0, -0.95),
    ( -4.6, -0.90),  # Tower Bridge
    ( -2.2, -0.88),
    ( -0.2, -0.88),  # London Bridge
    (  2.2, -0.86),
    (  4.4, -0.84),
    (  6.8, -0.86),  # Westminster Bridge
    (  9.2, -1.00),
    ( 12.0, -1.35),
    ( 16.0, -1.95),
    ( 22.0, -2.70),
    ( 30.0, -3.40),
]

TOWER_BRIDGE_X = -4.6
LONDON_BRIDGE_X = -0.2
WESTMINSTER_BRIDGE_X = 6.8


def thames_y_at(x: float) -> float:
    """Linearly interpolate the River Thames centerline Y coordinate at X."""
    if x <= THAMES_POINTS[0][0]:
        return THAMES_POINTS[0][1]
    if x >= THAMES_POINTS[-1][0]:
        return THAMES_POINTS[-1][1]
    for i in range(len(THAMES_POINTS) - 1):
        x0, y0 = THAMES_POINTS[i]
        x1, y1 = THAMES_POINTS[i + 1]
        if x0 <= x <= x1:
            t = (x - x0) / (x1 - x0) if x1 != x0 else 0.0
            return y0 + t * (y1 - y0)
    return THAMES_POINTS[-1][1]


def thames_tangent_at(x: float) -> Tuple[float, float]:
    """Return unit tangent (tx, ty) of the River Thames centerline at X."""
    eps = 0.15
    x_lo = max(CITY_X_MIN, x - eps)
    x_hi = min(CITY_X_MAX, x + eps)
    y_lo = thames_y_at(x_lo)
    y_hi = thames_y_at(x_hi)
    dx = x_hi - x_lo
    dy = y_hi - y_lo
    mag = math.hypot(dx, dy) or 1.0
    return (dx / mag, dy / mag)


BRIDGES: Dict[str, Tuple[float, float, float]] = {
    "tower": (
        TOWER_BRIDGE_X,
        thames_y_at(TOWER_BRIDGE_X),
        math.atan2(*reversed(thames_tangent_at(TOWER_BRIDGE_X))),
    ),
    "london": (
        LONDON_BRIDGE_X,
        thames_y_at(LONDON_BRIDGE_X),
        math.atan2(*reversed(thames_tangent_at(LONDON_BRIDGE_X))),
    ),
    "westminster": (
        WESTMINSTER_BRIDGE_X,
        thames_y_at(WESTMINSTER_BRIDGE_X),
        math.atan2(*reversed(thames_tangent_at(WESTMINSTER_BRIDGE_X))),
    ),
}

# ---------------------------------------------------------------------------
# Blender Collection Names (owned across tools/blender/london/*.py)
# ---------------------------------------------------------------------------
COLL_BASE = "LDN_Base"
COLL_FABRIC = "LDN_CityFabric"
COLL_REDHOOK = "LDN_RedHook"
COLL_CLOCK_MILLS = "LDN_ClockMills"
COLL_RAIL_GLASS = "LDN_RailGlass"
COLL_OBS_MINT = "LDN_ObsMint"
COLL_CONS_VAULTS = "LDN_ConsVaults"
COLL_PRESS_TEL = "LDN_PressTel"
COLL_FOUNDRY_ATMOS = "LDN_FoundryAtmos"
COLL_RIG = "LDN_CameraAndLights"


# ---------------------------------------------------------------------------
# 13 Victorian London Districts (Chapter 0..12)
# NamedTuple supports both 7-tuple unpacking and attribute access.
# ---------------------------------------------------------------------------
class DistrictSpec(NamedTuple):
    x: float
    y: float
    radius: float
    beacon_z: float
    collection_name: str
    title: str
    hue_hex: str


DISTRICTS: Dict[int, DistrictSpec] = {
    0:  DistrictSpec(-7.0,  2.7, 1.45, 2.35, COLL_REDHOOK,       "Red Hook Textile Factory",    "#E5A94C"),
    1:  DistrictSpec(-3.5,  4.0, 1.25, 2.10, COLL_CLOCK_MILLS,   "Sifting Sorting Mills",       "#62B874"),
    2:  DistrictSpec( 0.0,  5.8, 1.25, 2.20, COLL_RAIL_GLASS,    "Shutterglass Exchange",       "#8FB6DE"),
    3:  DistrictSpec( 1.5,  2.3, 1.20, 1.80, COLL_CLOCK_MILLS,   "Big Ben Clockworks",          "#F6C453"),
    4:  DistrictSpec(-2.4, -4.4, 1.35, 1.95, COLL_RAIL_GLASS,    "Thames Underground Railworks","#A3C3FF"),
    5:  DistrictSpec( 0.4, -7.2, 1.35, 2.15, COLL_CONS_VAULTS,   "Kew Botanical Conservatory",  "#7CC9A0"),
    6:  DistrictSpec( 3.9, -4.2, 1.30, 2.15, COLL_CONS_VAULTS,   "Royal Ledger Vaults",         "#E86F7A"),
    7:  DistrictSpec(-6.9, -4.7, 1.30, 2.45, COLL_OBS_MINT,      "Greenwich Observatory",       "#90D2BE"),
    8:  DistrictSpec(-3.7, -8.0, 1.25, 2.20, COLL_OBS_MINT,      "Royal Mint Combinatorium",    "#F0A050"),
    9:  DistrictSpec( 5.3,  4.3, 1.25, 2.35, COLL_PRESS_TEL,     "Fleet Street Press",          "#BD9AF4"),
    10: DistrictSpec(-6.0,  6.6, 1.20, 2.75, COLL_PRESS_TEL,     "Thames Telegraph Switchboard","#F08A45"),
    11: DistrictSpec( 5.4, -7.6, 1.35, 2.55, COLL_FOUNDRY_ATMOS, "Westminster Iron Foundry",    "#E0B566"),
    12: DistrictSpec( 9.2,  2.7, 1.45, 3.45, COLL_FOUNDRY_ATMOS, "The Thames Citadel",          "#E85D6C"),
}

# Hope Brewery, the thirteenth chapter. It is one of the works of the city's fabric (`brewery` in `london/city_fabric.py`) and no
# landmark that the city keeps clear of, so it stays out of `DISTRICTS`: with it there, the city would be laid out anew.
# Its place is the middle of the brewhouse tower and the ridge of the lantern on it.
BREWERY = 13
# Loving Cup Pottery, the fourteenth, likewise: `pottery` in `london/city_fabric.py`. Its place is the tallest of its bottle kilns.
POTTERY = 14
# Every district of the map: what has an anchor, an outline and a plate in the app.
MAP_DISTRICTS: Dict[int, DistrictSpec] = {
    **DISTRICTS,
    BREWERY: DistrictSpec(-10.75, 7.63, 1.30, 2.02, COLL_FABRIC, "Hope Brewery", "#9DBB4A"),
    POTTERY: DistrictSpec(-2.95, 7.56, 1.10, 1.50, COLL_FABRIC, "Loving Cup Pottery", "#D2876B"),
}

# Tight exclusion radii around each hero landmark so city_fabric.py can pack
# 250+ Georgian townhouses, trees, and Wren spires right up to every hero courtyard
# without colliding with hero facades.
# Royal Duelling Amphitheatre, the venue for matches between two players: x, y, height of its flag. It is no chapter, so it
# stays out of `DISTRICTS`. It stands on the open space that `city_base.OPEN_SPACES` calls "arena".
ARENA: Tuple[float, float, float] = (1.30, -3.98, 1.30)

HERO_CLEARANCE_RADIUS: Dict[int, float] = {
    0:  1.85,  # Red Hook Textile Factory + dock pier courtyard
    1:  1.55,  # Sifting Sorting Mills
    2:  1.55,  # Shutterglass Exchange
    3:  1.55,  # Big Ben Clockworks
    4:  1.65,  # Thames Underground Railworks
    5:  1.65,  # Kew Botanical Conservatory
    6:  1.60,  # Royal Ledger Vaults
    7:  1.60,  # Greenwich Observatory
    8:  1.55,  # Royal Mint Combinatorium
    9:  1.55,  # Fleet Street Press
    10: 1.50,  # Thames Telegraph Switchboard
    11: 1.65,  # Westminster Iron Foundry
    12: 1.95,  # The Thames Citadel (St. Paul's-scale eastern headland dome)
}

# Directed progression routes matching `after` dependencies in london_districts.json
PROGRESSION_ROADS: List[Tuple[int, int]] = [
    (0, 1),   # Red Hook -> Sifting Sorting Mills
    (0, 7),   # Red Hook -> Greenwich Observatory
    (0, 10),  # Red Hook -> Thames Telegraph Switchboard
    (1, 2),   # Sifting Sorting Mills -> Shutterglass Exchange
    (1, 3),   # Sifting Sorting Mills -> Big Ben Clockworks
    (1, 4),   # Sifting Sorting Mills -> Thames Underground Railworks
    (1, 6),   # Sifting Sorting Mills -> Royal Ledger Vaults
    (4, 5),   # Thames Underground Railworks -> Kew Botanical Conservatory
    (7, 8),   # Greenwich Observatory -> Royal Mint Combinatorium
    (7, 11),  # Greenwich Observatory -> Westminster Iron Foundry
    (3, 9),   # Big Ben Clockworks -> Fleet Street Press
    (3, 12),  # Big Ben Clockworks -> The Thames Citadel
    (0, 13),  # Red Hook -> Hope Brewery
    (0, 14),  # Red Hook -> Loving Cup Pottery
]

# ---------------------------------------------------------------------------
# Street plan shared by city_base.py (paves it and fills it with traffic) and
# city_fabric.py (lines it with terraces, shops and works): (half_width, points).
# Every street clears every landmark's `radius`.
# ---------------------------------------------------------------------------
STREETS: List[Tuple[float, List[Tuple[float, float]]]] = [
    # North bank, running east-west
    (0.26, [(-30.0, 8.6), (-9.0, 8.5), (0.0, 8.4), (9.0, 8.5), (30.0, 8.8)]),
    (0.20, [(-30.0, 11.4), (0.0, 11.2), (30.0, 11.5)]),
    (0.20, [(-30.0, 14.2), (30.0, 14.2)]),
    (0.18, [(-30.0, 17.2), (30.0, 17.2)]),
    (0.20, [(-30.0, 4.6), (-17.0, 4.8), (-9.2, 5.0)]),
    (0.20, [(11.6, 5.4), (17.0, 5.2), (30.0, 5.0)]),
    # North bank, running north-south; the first three carry on from the bridges
    (0.24, [(-4.6, 1.0), (-5.1, 2.6), (-5.1, 4.2), (-4.45, 5.8), (-4.4, 8.4), (-4.6, 21.0)]),
    (0.24, [(-0.2, 1.0), (-0.75, 2.8), (-1.55, 4.8), (-1.6, 8.4), (-1.4, 21.0)]),
    (0.24, [(6.8, 1.0), (7.1, 3.2), (7.2, 8.4), (7.4, 21.0)]),
    (0.18, [(2.95, 1.2), (2.95, 8.4), (3.0, 21.0)]),
    (0.20, [(-9.2, 1.2), (-9.2, 21.0)]),
    (0.20, [(-13.0, 1.0), (-13.2, 21.0)]),
    (0.20, [(-17.4, 0.6), (-17.8, 21.0)]),
    (0.20, [(11.6, 1.0), (11.8, 21.0)]),
    (0.20, [(15.6, 0.6), (16.0, 21.0)]),
    (0.20, [(20.0, 0.2), (20.6, 21.0)]),
    # South bank, running east-west
    (0.26, [(-30.0, -7.2), (-9.0, -6.7), (-5.2, -6.35), (-2.4, -6.05), (0.4, -5.55), (3.9, -5.85), (5.4, -6.0), (9.0, -6.0), (30.0, -6.8)]),
    (0.24, [(-30.0, -10.2), (0.0, -9.9), (30.0, -10.2)]),
    # South bank, running north-south; the first three carry on from the bridges
    (0.24, [(-4.6, -2.8), (-4.7, -4.4), (-5.2, -6.35), (-5.4, -13.0)]),
    (0.24, [(-0.2, -2.8), (-0.3, -5.6)]),
    (0.24, [(6.8, -2.8), (6.9, -6.0), (7.3, -8.0), (7.6, -13.0)]),
    (0.20, [(-1.7, -6.0), (-1.7, -13.0)]),
    (0.20, [(2.9, -5.8), (2.9, -13.0)]),
    (0.20, [(-9.8, -3.2), (-9.8, -13.0)]),
    (0.20, [(10.8, -3.3), (11.2, -13.0)]),
    (0.20, [(14.6, -3.8), (15.0, -13.0)]),
    (0.20, [(-14.0, -3.8), (-14.0, -13.0)]),
]


def street_distance(x: float, y: float) -> float:
    """Distance from `(x, y)` to the nearest kerb; negative on the carriageway."""
    best = 1e9
    for half_w, pts in STREETS:
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            dx, dy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy) - half_w)
    return best


# ---------------------------------------------------------------------------
# Scenic Engraved Thames-Side Panorama Camera (16:10, Full-Bleed Horizon)
# ---------------------------------------------------------------------------
RES_X = 1600
RES_Y = 1000
RENDER_ASPECT = RES_X / RES_Y  # 1.6

CAM_LENS = 42.0
CAM_SENSOR_MM = 36.0
CAM_TARGET: Tuple[float, float, float] = (0.35, -1.30, 1.20)
CAM_DISTANCE = 30.5
CAM_AZ_DEG = 4.5    # Classical gentle 3/4 oblique engraving viewpoint
CAM_EL_DEG = 29.0   # High enough to look down onto the river, low enough to keep a skyline


def compute_camera_location() -> Tuple[float, float, float]:
    """Return world-space (x, y, z) camera position for the engraved London panorama."""
    az = math.radians(CAM_AZ_DEG)
    el = math.radians(CAM_EL_DEG)
    horiz = CAM_DISTANCE * math.cos(el)
    cx = CAM_TARGET[0] + horiz * math.sin(az)
    cy = CAM_TARGET[1] - horiz * math.cos(az)
    cz = CAM_TARGET[2] + CAM_DISTANCE * math.sin(el)
    return (cx, cy, cz)


CAM_LOCATION: Tuple[float, float, float] = compute_camera_location()


def project_world_to_uv(x: float, y: float, z: float) -> Tuple[float, float]:
    """Project a 3D world point to screen-space (u, v) in [0, 1]^2 (u right, v down).

    Exact analytical match to Blender's perspective camera (`sensor_fit='HORIZONTAL'`,
    `sensor_width=CAM_SENSOR_MM`, `lens=CAM_LENS`, `RES_X x RES_Y`).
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
    cam_z = px * fx + py * fy + pz * fz
    if cam_z <= 1e-4:
        cam_z = 1e-4

    half_w = (CAM_SENSOR_MM * 0.5) / CAM_LENS
    half_h = half_w / RENDER_ASPECT

    ndc_x = (cam_x / cam_z) / half_w
    ndc_y = (cam_y / cam_z) / half_h

    u = 0.5 + 0.5 * ndc_x
    v = 0.5 - 0.5 * ndc_y
    return (u, v)


def hex_to_rgba(hex_str: str, alpha: float = 1.0) -> Tuple[float, float, float, float]:
    """Convert `#RRGGBB` sRGB hex color to linear RGBA tuple for Blender shaders."""
    h = hex_str.lstrip("#")
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0

    def _srgb_to_linear(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (_srgb_to_linear(r), _srgb_to_linear(g), _srgb_to_linear(b), alpha)


def is_clear_of_districts_and_river(
    x: float,
    y: float,
    district_pad: float = 0.0,
    river_pad: float = 0.45,
    use_hero_clearance: bool = True,
) -> bool:
    """Return True if (x, y) is safely outside all 13 hero footprints, bridges, and the Thames."""
    if abs(y - thames_y_at(x)) < (THAMES_HALF_WIDTH + river_pad):
        return False
    # Keep bridge approach roadways clear
    for bx in (TOWER_BRIDGE_X, LONDON_BRIDGE_X, WESTMINSTER_BRIDGE_X):
        by = thames_y_at(bx)
        if abs(x - bx) < 0.72 and abs(y - by) < (THAMES_HALF_WIDTH + 1.15):
            return False
    for ch, spec in DISTRICTS.items():
        base_r = HERO_CLEARANCE_RADIUS[ch] if use_hero_clearance else spec.radius
        if math.hypot(x - spec.x, y - spec.y) < (base_r + district_pad):
            return False
    return True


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
