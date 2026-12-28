"""Red Hook Textile Factory — 10 Unique Copperplate-Engraved Dungeon Basements (B1..B10).

Each basement module builds strictly inside `coords.py` Slot 1 bounds:
  X in [-5.4, 5.4], Y in [-2.0, 2.2], Z in [-3.4, -0.35]
with 8 clear architectural room stations at `coords.ROOM_COORDS_BY_DEPTH[1]`.
"""

from __future__ import annotations

import importlib
from typing import Callable, Dict, Tuple

BASEMENT_REGISTRY: Dict[str, Tuple[str, str]] = {
    "b01": ("b01_cisterns", "build_b01"),
    "b02": ("b02_millworks", "build_b02"),
    "b03": ("b03_clockwork", "build_b03"),
    "b04": ("b04_conduits", "build_b04"),
    "b05": ("b05_archives", "build_b05"),
    "b06": ("b06_alchemy", "build_b06"),
    "b07": ("b07_linotype", "build_b07"),
    "b08": ("b08_boilers", "build_b08"),
    "b09": ("b09_viaduct", "build_b09"),
    "b10": ("b10_cathedral", "build_b10"),
}


def get_basement_builder(code: str) -> Callable:
    """Import and return `build_bNN(coll)` for basement code `'b01'..'b10'`."""
    mod_name, fn_name = BASEMENT_REGISTRY[code]
    try:
        mod = importlib.import_module(f".{mod_name}", package=__name__)
    except ImportError:
        mod = importlib.import_module(f"redhook_basements.{mod_name}")
    mod = importlib.reload(mod)
    return getattr(mod, fn_name)


__all__ = ["BASEMENT_REGISTRY", "get_basement_builder"]
