# The Royal Duelling Amphitheatre: art for 1v1 matches

A venue for matches between two players, drawn in the style of the 3D Victorian map. This is art and positions only: nothing in
the app opens it yet, and it contains no match logic. It was drawn to fit the backend on `feat/convex-web-backend`
(`convex/matches.ts`, `convex/lib/matchEngine.ts`) as of commit `c0c5858`.

| What | Where |
| --- | --- |
| The building cut open, 2048 x 1600, transparent | `resources/props/cutaway_arena.webp` |
| 32 named places in it, as fractions from its top left corner | `resources/3d/arena_anchors.json` |
| The building in the city, on the south bank beside London Bridge | `resources/props/london_atlas.webp` |
| Its position in the city: `uv` for a label, `base_uv` for its foot | `arena` in `resources/3d/london_anchors.json` |
| Models | `tools/blender/district_cutaways/duel_arena.py`, `tools/blender/london/amphitheatre.py` |

## What stands for what

Blue is always left and seat 0, red is always right and seat 1.

| In a match | In the picture | Places |
| --- | --- | --- |
| The two players | Duellists at rival calculating engines | `blue_duellist`, `red_duellist`, `blue_engine`, `red_engine` |
| `score` | Figure drums on the great board | `blue_score`, `red_score` |
| Lockout problems worth 100 to 500, `claimedBy` | Five shields, each in its holder's colour; white is still open | `shield_100` .. `shield_500` |
| `liveProgress.passed / total` | A horse race, one lane a side | `blue_race_start` to `blue_race_finish`, same for red |
| `endsAt` | The clock over the ring | `clock` |
| Countdown, winner, draw | The umpire with bell and two flags | `umpire` |
| Ranked queue | Waiting bench with numbered tickets | `waiting_bench` |
| Pairing by closest rating | Two rivals on the great balance | `scales` |
| Rating and rank | Ladder of ranks, seven badges | `ladder`, `badges` |
| Rating change after a match | Two reckoners at an arithmometer | `reckoners` |
| Private room and join code | Sealed letter of challenge | `challenges` |
| `postMatchSubmissions` | Phonograph playing old matches | `replays` |

The board is painted with sample values (600 to 500, three of fifteen minutes left, 400 still open). A live match should draw its
own numbers, shields and horses over them at the places above.

## Suggested ranks

The names are painted on the ladder. The bands are only a suggestion around the backend's starting rating of 1500; no code uses them.

| Badge | Rank | Rating |
| --- | --- | --- |
| VII, crown | Champion | 2200 and up |
| VI, gold | Master | 2000 to 2199 |
| V, silver | Engineer | 1800 to 1999 |
| IV, steel | Foreman | 1600 to 1799 |
| III, brass | Artificer | 1400 to 1599 (new players start here) |
| II, copper | Journeyman | 1200 to 1399 |
| I, iron | Apprentice | below 1200 |

## Showing it in the app

1. Add `"cutaway_arena"` to `PROP_FILES` in `app/rippope/props.blood` (and its count). It is left out for now so that nobody loads a
   picture that is not shown. `cutaway_crop` in `app/rippope/map/cutaway_anchors.blood` already knows it.
2. The floors, the lift and its shaft line up with the twelve district buildings, so the map's floor zoom and lift work unchanged.
3. The arena is not a chapter. `london_districts` and the campaign must stay at chapters 0 to 12, so give it its own way in from the map.
4. In the city view the Kew Conservatory label covers the left of the arena's dome. A label at the arena's `uv` fits above it; check the pair
   at small window sizes.

To render again after changing a model:

```sh
B="/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python"
DIST_CHAPTERS=arena $B tools/blender/render_districts.py   # the building, about 2 minutes
$B tools/blender/render_london.py                          # the city, about 8 minutes
```
