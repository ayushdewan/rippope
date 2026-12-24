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
| Cmd+Shift+D | Open or close the debugger |
| Cmd+Shift+F | Format code |
| Cmd+, | Preferences: language, code colors, sound, card motion, line numbers |

## Test cards

Tests are playing cards. Samples lie face up; hidden tests are a fanned hand, face down. A run scores
them one at a time in step with the arena: matching numbers turn green, the rest get a red cross, and
each hidden card turns over. Hidden answers are scored the same way with their numbers smudged, and long
ones show only their beginning. The rail above the cards holds a gem for every test, which lights when its
card passes and cracks when it fails. After the fight, click a hidden card to see its details. Preferences has a switch
that holds the cards still, which also lets the app idle.

## Debugger

Debug runs the code in the editor on a sample and replays it as a factory. It never judges the code or
clears a room. Every variable is a machine: numbers sit on dials, arrays and queues ride conveyors, stacks
fill a silo, heaps hang as trees, and sets, maps, records and grids get racks, drawers and shelves. When a
line uses one variable to change another, the value travels between them as a parcel. Little flags mark the
variables that index an array, and a bright frame shows what the next line will touch.

| Control | Action |
|---|---|
| Space | Play or pause |
| Left / Right | Step back or forward |
| Home / End | First or last step |
| Click a machine | Watch its variable, or stop watching it |
| Click a line of code | Run on to the next time it is reached |
| Esc | Back to the code |

Watched variables list every change, with buttons to jump between them; "Stop on change" pauses playback at
each one. Besides the samples, the program can be fed whatever text is on the clipboard.

It follows C++ and Python, up to 3000 steps. The whole run is recorded first, so stepping back costs
nothing. Python is traced by the interpreter. C++ is rewritten by `resources/debug/instrument.py`, which
uses the libclang inside Xcode to add a recording call to each statement; it needs no special permissions.
The first 48 items of a container are shown, and `sort` comparators are not stepped into.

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

The rooms, bridges, braziers, chests and backdrops were painted the same way, with Tavi and the creatures as
style references. The rooms and the bridge were painted over blockouts of the map's isometric grid, so they
line up with it. `tools/build_props.py` (needs Pillow and numpy) bakes `resources/props/src/*.webp` into
`resources/props`: it cuts the bridge into slabs, puts the fires out for sealed rooms and bends the painted
flame into a loop. Run it with `--blockouts DIR` to get the blockouts for new art.

Headings and buttons are set in [Grenze](https://github.com/Omnibus-Type/Grenze) (SIL Open Font License,
see `resources/fonts/Grenze-OFL.txt`). Themes change the code colors only; the rest of the interface
keeps the game's palette, defined in `app/rippope/theme.blood`.

Progress is stored in `~/.config/rippope/progress.txt`. Code that passes is kept in
`~/.config/rippope/solutions` as plain files such as `1068.cpp`, one per problem and language, and can
be loaded back from the right-hand panel. Marking a room cleared by hand keeps its code too.

## Drawing

Blood's `ui` lays out the interface, handles input and serves accessibility, but it draws nothing: `pkg/render`
takes the frame it encodes and draws it with [bgpu](https://github.com/Joseluk/bgpu), Blood's port of wgpu.
Everything goes through one pass in linear light, so the panels, cards, letters and painted art share the same
lights: two lamps above the window, every flame on screen, the glowing buttons and the caret.

A surface says what it is made of with `render.made_of(color, .Stone)`; the palette in `theme.blood` does it for
most of them. The material travels in the last thousandths of the color's alpha, because `ui` has no field for it.

bgpu has no Metal back end yet, so it runs on Vulkan through [MoltenVK](https://github.com/KhronosGroup/MoltenVK).
`vendor/bgpu` is a copy with two small changes, listed in its README.

## In a browser

```bash
tools/build_web.py
python3 -m http.server -d build/web 8000
```

`build/web` is a static site of about 5 MB that any web server can host, over HTTPS or on localhost. It needs `uv`
and `wasm-ld` (`brew install lld`) to build, and a browser with WebGPU to run.

It is the same app: `app/web` compiles it to WebAssembly, and `web/` gives it a page. bgpu cannot draw in a browser
yet, so `web/renderer.js` repeats the passes of `pkg/render/renderer.blood` on the browser's WebGPU with the same
shaders. Change one and the other has to follow; the same goes for the text rules in `web/text.js` and `host_mac.m`.

Programs are built and run on the visitor's machine, and nothing is sent anywhere. The first C++ run downloads
[Clang](https://www.npmjs.com/package/@yowasp/clang) (20 MB) and the first Python run
[Pyodide](https://pyodide.org) (6 MB), both from jsDelivr. Progress and solutions are kept in the browser's storage.

What the browser cannot do:

- Judge Rust or Blood, or debug C++.
- Catch C++ exceptions. A program that throws one ends with a runtime error.
- Recurse deeply. C++ gets somewhere between 5,000 and 20,000 nested calls.
- Hold 64 bits in a C++ `long`, which has 32 there, as on Windows. `long long` is the same everywhere.
- Read the interface to a screen reader.

## Building

Needs the [Blood](https://github.com/anomalyco/blood) 0.0.19 toolchain and Xcode.

```bash
tools/fetch_moltenvk.sh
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
