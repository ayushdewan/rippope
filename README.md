# rippope

A native macOS code editor disguised as a dungeon crawler. You play Tavi Emberquill, a wandering
runeblade, and every room is a problem from the [CSES Problem Set](https://cses.fi/problemset/).

## The dungeon

- 400 rooms in 18 realms, one realm per CSES chapter, split into floors of up to eight rooms.
- Rooms follow the chapter's order. A room opens when either of the two before it is cleared.
- The stairs down unseal once three quarters of a floor is cleared.
- Each realm waits for the topic it builds on, for example trees after graphs.

203 rooms have local trials that run with Cmd+Enter, including the whole opening realm. Problems with
several correct answers are verified by a checker. The trials are small, so a slow solution can pass
here and still time out on cses.fi. For the other rooms, submit on cses.fi and mark the room cleared
once it is accepted.

| Key | Action |
|---|---|
| Cmd+M | Dungeon map |
| Left / Right, Enter | Walk between rooms, enter one (map) |
| Cmd+Enter | Run local trials |
| Cmd+Shift+F | Format code |
| Cmd+, | Preferences: language, code colors, sound, line numbers |

## Tavi and the arena

The arena under the trials replays each run as one exchange per test case. Tavi's gear follows the
structure of the code in the editor: loops and their nesting, branches, functions, recursion,
containers and library algorithms. Comments, strings and length alone count for nothing.

| Power | Gear |
|---|---|
| 0 | Scribe |
| 10 | Runeblade |
| 24 | Warden |
| 42 | Archmage |

Her sprites were generated with Higgsfield. `tools/build_sprites.py` (needs Pillow) bakes
`resources/sprites/src/*.png` into the files the game loads, named `tierN_{idle,cast,victory,hurt}`.
A missing pose falls back to that tier's idle.

Nine creatures guard the rooms: six kinds spread across the realms and three bosses, one of which holds
the last room of each floor. Their art (`foe_*.webp`) was generated from Tavi's first sprite so it shares
her style, and the same script cuts it out and bakes it.

Headings and buttons are set in [Grenze](https://github.com/Omnibus-Type/Grenze) (SIL Open Font License,
see `resources/fonts/Grenze-OFL.txt`). Themes change the code colors only; the rest of the interface
keeps the game's palette, defined in `app/rippope/theme.blood`.

Progress is stored in `~/.config/rippope/progress.txt`. Code that passes is kept in
`~/.config/rippope/solutions` as plain files such as `1068.cpp`, one per problem and language, and can
be loaded back from the right-hand panel. Marking a room cleared by hand keeps its code too.

## Building

Needs the [Blood](https://github.com/anomalyco/blood) 0.0.19 toolchain and Xcode.

```bash
blood build app/rippope -o build/rippope
./build/rippope
blood test
```

Run it from the repository root so it finds `resources`. Math is set in STIX Two, which ships with
macOS. If the build reports
`ptr type is only supported in -opaque-pointers mode` or cannot find `AudioToolbox.h`, an older
clang is shadowing Apple's. Put the system one first:

```bash
export PATH="/usr/bin:$PATH" SDKROOT="$(xcrun --show-sdk-path)"
```

## Problem catalog

`tools/build_catalog.py` regenerates `app/rippope/catalog_data.blood` from the public task index
(IDs, titles, chapters and limits). The quest briefs in `tools/quest_briefs.tsv` are written for this
game; each room links to its official statement.

`tools/build_trials.py` regenerates `app/rippope/trials_data.blood`. Its inputs are made for this game
and its answers come from the reference solutions in that file.

The CSES Problem Set is by Antti Laaksonen and contributors, licensed under
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
