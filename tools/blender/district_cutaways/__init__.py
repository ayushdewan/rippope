"""14 Unique Victorian London District Architectural Section Cutaways (Ch 01..Ch 14).

Each module exposes `build_district_cutaway(coll)` building a complete 3-bay
orthographic section cutaway aligned to `tools/blender/coords.py` (`Z0=0.0`,
`Z1=-3.4`, `Z2=-6.8`, 8 room stations per bay at `ROOM_COORDS_BY_DEPTH[0..2]`)
using the shared hand-colored copperplate engraving materials in
`tools/blender/engraving_style.py`.
"""

from __future__ import annotations

from typing import Dict, Tuple

# chapter_id -> (module_name, district_slug, display_title)
DISTRICT_CUTAWAYS: Dict[int, Tuple[str, str, str]] = {
    1:  ("ch01_sorting_mills",    "sorting",  "Sifting Sorting Mills"),
    2:  ("ch02_shutterglass",     "search",   "Shutterglass Exchange"),
    3:  ("ch03_big_ben",          "dp",       "Big Ben Clockworks"),
    4:  ("ch04_railworks",        "graphs",   "Thames Underground Railworks"),
    5:  ("ch05_kew_conservatory", "trees",    "Kew Botanical Conservatory"),
    6:  ("ch06_ledger_vaults",    "ds",       "Royal Ledger Vaults"),
    7:  ("ch07_observatory",      "math",     "Greenwich Observatory"),
    8:  ("ch08_royal_mint",       "combo",    "Royal Mint Combinatorium"),
    9:  ("ch09_fleet_press",      "strings",  "Fleet Street Press"),
    10: ("ch10_telegraph",        "bits",     "Thames Telegraph Switchboard"),
    11: ("ch11_iron_foundry",     "geometry", "Westminster Iron Foundry"),
    12: ("ch12_thames_citadel",   "mastery",  "The Thames Citadel"),
    13: ("ch13_hope_brewery",     "codejam",  "Hope Brewery"),
    14: ("ch14_loving_cup_pottery", "hackercup", "Loving Cup Pottery"),
}

# The venue for matches between two players. It belongs to no chapter, so it is kept out of the table above.
ARENA_CUTAWAY: Tuple[str, str, str] = ("duel_arena", "arena", "Royal Duelling Amphitheatre")


def cutaway_spec(plate: str) -> Tuple[str, str, str]:
    """`(module_name, slug, display_title)` for plate name `ch01`..`ch14` or `arena`."""
    return ARENA_CUTAWAY if plate == "arena" else DISTRICT_CUTAWAYS[int(plate[2:])]


__all__ = ["ARENA_CUTAWAY", "DISTRICT_CUTAWAYS", "cutaway_spec"]
