# The Royal Duelling Amphitheatre: 1v1 matches

The venue for matches between two players, on the map of London. Click it in the browser version to be paired with another player:
both get the same problem, and the first to pass every test wins. The desktop app shows it but has no way to other players.

## How a duel goes through the code

| Step | Where |
| --- | --- |
| The building on the map: outline, marker, plate, click | `app/rippope/map/amphitheatre.blood`, which asks the host with `Effect.OpenArena` |
| Panel over the cutaway, and the clock in the top bar | `web/src/duel/ArenaPanel.tsx`, `web/src/duel/DuelBar.tsx` |
| The rival in the top bar: what they say, and the figure that acts it out | `web/src/duel/lines.ts`, `Duellist.tsx`, `duelBar.css` |
| Queueing, and following the match through reloads | `web/src/duel/useDuel.ts` |
| Queue, pairing, countdown, result | `convex/matches.ts` (`enqueueRanked`, `beginActiveMatch`, `watchMatch`) |
| The duel's room, starter code and own drafts (`matches/<id>/...`) | `app/rippope/duel.blood`, told by the page through `rippope_web_duel` |

**Who meets whom** is up to `MATCHMAKING` in `convex/lib/protocol.ts`. `"random"` takes anyone who waits and shares a language.
`"elo"` takes the closest rating, within a window that widens the longer someone waits. Both are in `pickOpponent` in
`convex/lib/matchEngine.ts`, which is the place for another way of pairing. Ratings already change after every duel, also after random ones.

Whoever waits asks again every 20 seconds (`matchQueueBeatMs`), and a ticket nobody renews is void after two minutes. Problems come
from those rated 800 to 1600 (`matchProblemMinRating`, `matchProblemMaxRating`). Every duel, that of a chosen chapter too, leaves
out the problems whose tests may take more than 2 minutes together (`testBudgetMs`).

**Leaving** a duel by closing the page or signing out shows the rival a notice at once; a page that crashed or lost its connection
is noticed after 75 seconds (2.5 times `matchPresenceBeatMs`). Whoever is not back within a minute (`matchAwayMs`) loses, which the page
of the one who stayed claims with `claimAbandoned`. Reloading is fine, and so is looking at another tab. If both leave, whoever
is back first wins once the other has been gone for a minute; if nobody comes back, the duel runs out as usual.

## The art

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

## Good to know

1. The page shows the cutaway itself, from `art/cutaway_arena.webp`. To show it inside the app too, add `"cutaway_arena"` to `PROP_FILES`
   in `app/rippope/props.blood` (and its count). `cutaway_crop` in `app/rippope/map/cutaway_anchors.blood` already knows it.
2. The floors, the lift and its shaft line up with the thirteen district buildings, so the map's floor zoom and lift would work unchanged.
3. The arena is not a chapter. `london_districts` and the campaign must stay at chapters 0 to 13. Its outline is row 14 of
   `london_outlines.blood`, which `tools/blender/outline_districts.py` writes.
4. The districts' labels keep clear of the arena's dome (`arena_sight`), which the Kew Conservatory label would cover otherwise.
5. Of the board only the clock and the two race lanes are live. Scores and shields matter once lockout matches can be started here.

To render again after changing a model:

```sh
B="/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python"
DIST_CHAPTERS=arena $B tools/blender/render_districts.py   # the building, about 2 minutes
$B tools/blender/render_london.py                          # the city, about 8 minutes
```
