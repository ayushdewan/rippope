# rippope

A native macOS code editor disguised as a dungeon crawler. You play Ca++erine, a Victorian
foundry artificer (or Perry Thornberg, a Victorian gaslamp alchemist, in Python), and every room is a problem from the [CSES Problem Set](https://cses.fi/problemset/).

![rippope demo: dungeon map, local judge battle on Sum of Two Values, and visual factory debugger](docs/media/demo.webp)

*Isometric dungeon map, live local judging with battle cards on CSES 1640 (Sum of Two Values), and the visual factory debugger stepping through the same C++20 solution ([MP4 version](docs/media/demo.mp4)).*

## The dungeon

![Lanternroot Cellars dungeon map showing cleared treasure rooms, sealed doors, and Ca++erine in Permutations](docs/media/dungeon-map.webp)

- 400 rooms in 18 realms, one realm per CSES chapter, split into floors of up to eight rooms.
- Rooms follow the chapter's order. A room opens when either of the two before it is cleared.
- The stairs down unseal once three quarters of a floor is cleared.
- Each realm waits for the topic it builds on, for example trees after graphs.

203 rooms have local trials that run with Cmd+Enter, including the whole opening realm. Problems with
several correct answers are verified by a checker, and both the time and the memory limit are enforced. The trials are small, so a slow solution can pass
here and still time out on cses.fi. For the other rooms, submit on cses.fi and mark the room cleared
once it is accepted.

| Key | Action |
|---|---|
| Cmd+M | Dungeon map |
| Left / Right, Enter | Walk between rooms, enter one (map) |
| Page Up / Page Down | Go ten problems back or on in a machine with many (map) |
| Shift+Left / Shift+Right | Go to the machine before or after (map) |
| Cmd+Enter, Cmd+. | Run local trials, stop them |
| Cmd+S | Save now |
| Cmd+F / Ctrl+F | Find in code (Cmd+G / F3 for next match, Ctrl+H / Cmd+Opt+F for replace) |
| Ctrl+Space | Trigger inline symbol completion and docs |
| Cmd+Shift+D | Open or close the debugger |
| Cmd+Shift+F | Format code |
| Cmd+, | Preferences: language, code colors, sound, card motion, line numbers |

## Test cards

![Wrong Answer test cards showing per-token green matches, red crosses, cracked gems, and the battle arena](docs/media/test-cards.webp)

Tests are playing cards. Samples lie face up; hidden tests are a fanned hand, face down. A run scores
them one at a time in step with the arena: matching numbers turn green, the rest get a red cross, and
each hidden card turns over. Hidden answers are scored the same way with their numbers smudged, and long
ones show only their beginning. Cards turn over as their tests finish, so a slow test holds up only itself. The rail above the cards holds a gem for every test, which lights when its
card passes and cracks when it fails. After the fight, click a hidden card to see its details. Preferences has a switch
that holds the cards still, which also lets the app idle.

Twenty rooms end with a large test, which a program that is right but slow cannot finish in time. It runs last, and only if
all others pass. Then its card says so, as in "Right so far, but too slow: stopped after 2 s with 200,000 numbers." Only the
desktop app has these tests; duels are judged without them.

On the desktop a program's time is the time the processor works for it, so a busy computer does no harm, and a slower computer
than the one the limits were set on gives up to four times as much. A program that only waits is stopped as well.

## Debugger

![Visual factory debugger stepping through Sum of Two Values with dials, an array conveyor, a map rack, moving parcels, and watched variables](docs/media/debugger.webp)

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
each one. Besides the samples, the sidebar has an editable test input box for custom `stdin`.

It follows C++, Python, Rust, and Blood, up to 3000 steps. The whole run is recorded first, so stepping back costs
nothing. Python is traced by the interpreter. C++, Rust, and Blood are rewritten by the instrumenters in
`resources/debug/` to add a recording call to each statement; none need special permissions.
Large preallocated arrays and vectors (such as `MAXN` buffers) are fine: only the slots your program uses count toward the 511-element limit (at 512 elements the factory jams while keeping earlier steps playable), scattered use is shown as index → value, and `sort` comparators are not stepped into.

## Ca++erine, Perry Thornberg, and the arena

![Perry Thornberg in Python 3 Warden gear fighting the Loop Serpent on CSES 1193 Labyrinth](docs/media/arena-perry.webp)

The arena under the trials replays each run as one exchange per test case. Ca++erine's gear (and
Perry Thornberg's in Python) follows the structure of the code in the editor: loops and their
nesting, branches, functions, recursion, containers and library algorithms. Comments, strings and
length alone count for nothing.

| Power | Gear |
|---|---|
| 0 | Scribe |
| 10 | Runeblade |
| 24 | Warden |
| 42 | Archmage |

Their sprites were generated with Higgsfield. `tools/build_sprites.py` (needs Pillow) bakes
`resources/sprites/src/*.png` (Ca++erine) and `resources/sprites/src/perry/*.png` (Perry Thornberg)
into the files the game loads, named `tierN_{idle,cast,victory,hurt}` and `perry_tierN_*`.
A missing pose falls back to that tier's idle.

Nine creatures guard the rooms: six kinds spread across the realms and three bosses, one of which holds
the last room of each floor. Their art (`foe_*.webp`) shares the same hand-painted cel style, and the
same script cuts it out and bakes it.

A machine can have a creature of its own: the machine itself, come alive, in ink and watercolour like the city in
`tools/ink`. `tools/ink/foes/foes.tsv` says who lives where, and `tools/foe_table.py` turns it into
`app/rippope/foe_designs.blood`. A machine whose creature has no pictures yet keeps one of the nine. These creatures and
the heroes drawn to match are in `tools/ink/battle`, the city by day and by night in `tools/ink/final`. The game looks there
first, and in `resources` for what is not drawn that way yet. Only the hero of the language in use and
the creature of the open room are kept in memory (`app/rippope/wardrobe.blood`).

The rooms, bridges, braziers, chests and backdrops were painted the same way, with the heroes and creatures as
style references. The rooms and the bridge were painted over blockouts of the map's isometric grid, so they
line up with it. `tools/build_props.py` (needs Pillow and numpy) bakes `resources/props/src/*.webp` into
`resources/props`: it cuts the bridge into slabs, puts the fires out for sealed rooms and bends the painted
flame into a loop. Run it with `--blockouts DIR` to get the blockouts for new art.

Headings and buttons are set in [Grenze](https://github.com/Omnibus-Type/Grenze) (SIL Open Font License,
see `resources/fonts/Grenze-OFL.txt`), and math in the browser in STIX Two (the same license, see
`web/fonts/STIXTwo-OFL.txt`). Themes change the code colors only; the rest of the interface
keeps the game's palette, defined in `app/rippope/theme.blood`.

## Saving

The desktop app keeps everything in `~/.config/rippope` as plain files, named by problem and language
([in a browser](#what-leaves-the-browser) it is the browser's storage and your account):

| | |
|---|---|
| `drafts/cses/1068.cpp` | The newest code, passing or not |
| `solutions/cses/1068.cpp` | Code that passed, which the right-hand panel can load back. Marking a room cleared by hand keeps its code too |
| `progress.txt` | Cleared rooms, best times and preferences |
| `backup/` | `progress.txt` as it was at the last launch, and as an older version left it |

Code is saved a moment after you stop typing, when you switch rooms and when you quit. The button above the code
says where it stands, and saves at once when clicked. It says "Saved" only after the file was written; if that fails
it says why, keeps the code marked as unsaved and tries again. A file that cannot be read is never written over.

Files from before packs, such as `solutions/1068.cpp`, are still read and stay where they are.

## Architecture

The codebase is organized into five layers. Calls flow downward only, and `tools/check.py deps` runs `blood map --deps --json` in CI to reject any import outside `ALLOWED` or any undeclared dependency in a `package.blood` manifest.

```mermaid
flowchart TD
    Hosts["Hosts: desktop (main.blood, desk.blood), web (app/web, web/), headless (effect.blood)"]
    Shell["Shell: app/rippope/app.blood (AppState, Msg, Outbox)"]
    Features["Features: map/, edit/, run/, debug/, prefs/, dev/"]
    State["State: pkg/campaign, pkg/vault, pkg/content, pkg/lang"]
    Engines["Engines: pkg/editor, pkg/piece_table, pkg/judge, pkg/viz, pkg/game, pkg/render, pkg/sfx"]

    Hosts -->|"events and answers"| Shell
    Shell -.->|"Effect queue"| Hosts
    Shell --> Features
    Features --> State
    Features --> Engines
```

Feature folders under `app/rippope/` never import one another. `AppState` in `app/rippope/app.blood` owns all six feature states, routes `Msg` values to them, and handles actions that cross features, such as switching rooms or languages.

Everything that touches the outside world leaves `AppState` as an `Effect` in `Outbox` (`app/rippope/effect.blood`): compiling and judging code, recording debugger traces, saving files, playing audio, reading the clipboard, opening links, and firing haptics. Each host runs one `match` over `Effect` and passes results back through `AppState.judged`, `AppState.traced`, `AppState.kept`, and `AppState.pasted`. On macOS, `desk.blood` runs judge, trace, and save workers on separate channels so builds never block typing or drawing. In headless runs, `perform_headless` executes judge and trace effects inline for tests and screenshots.

The hour is an input like any other: hosts read the local clock and pass it in with `AppState.tell_time`, and
`app/rippope/daylight.blood` turns it into how much of the night shows. A picture with a `<name>_night.webp` next to it
changes with the hour. The app asks for the other version with `FetchArt`, gets it through `AppState.painted`, mixes the
two with `BlendArt` and lets go of the old one with `ForgetArt`. Setting `RIPPOPE_ART` to a folder, or to
several with `:` between them, tries out other art, file by file.

| Layer | Where it lives | Role |
|---|---|---|
| Hosts | `main.blood`, `desk.blood`, `disk.blood`, `effect.blood`, `app/web`, `web/` | Event loops, worker channels, storage, and GPU presentation |
| Shell | `app/rippope/app.blood`, `session.blood`, `theme.blood` | Owns `AppState`, advances clocks and animations, and coordinates features |
| Features | `map/`, `edit/`, `run/`, `debug/`, `prefs/`, `dev/` in `app/rippope` | Isolated namespaces, each with its own `State`, `Msg`, and `draw` function |
| State | `pkg/campaign`, `pkg/vault`, `pkg/content`, `pkg/lang` | Progression rules, save revisions, problem packs, and language specs |
| Engines | `pkg/editor`, `pkg/piece_table`, `pkg/judge`, `pkg/viz`, `pkg/game`, `pkg/render`, `pkg/sfx` | Text buffer and formatting, local judging and tracing, data-structure visualization lenses and layouts, particles, linear-light rendering, and sound synthesis |

Where common changes go:

- A new feature is a folder under `app/rippope/` and wiring in `app.blood`.
- An on/off preference is an entry in `app/rippope/prefs/prefs.blood` plus the callers that read it.
- A new language is a spec in `pkg/lang/specs.blood`, plus a tracer in `pkg/judge` if the debugger supports it.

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

It is the same app: `app/web` compiles it to WebAssembly, and `web/src` gives it a page, with accounts and
[duels against other players](docs/duel_arena.md). bgpu cannot draw in a browser yet, so `web/src/engine/renderer.js`
repeats the passes of `pkg/render/renderer.blood` on the browser's WebGPU with the same shaders. Change one and the other
has to follow; the same goes for the text rules in `web/src/engine/text.js` and `host_mac.m`.

The backend in `convex/` runs on [Convex](https://convex.dev). It keeps the accounts, saves and duels, and has programs
built and run in [Daytona](https://www.daytona.io) sandboxes, all four languages and the debugger included.

### What leaves the browser

- **Without an account**, code and progress stay in the browser's storage. Nothing can be run or debugged.
- **With an account**, drafts, solutions, progress and custom tests are saved to the backend as well. Each account has its
  own place in the browser's storage. Signing in takes in what was written there without an account; if the account has
  another version of a program, both end up in one file, the account's in comments.
- **Every run** sends the code and its input to the backend, which passes them on to a sandbox made for that run and deleted
  after it. The program has no network there. Code run on a problem's own trials is kept with the account; everything else
  about a run is deleted after a day, and debugger recordings after a week.
- **In a duel**, the rival sees your name, your rating and how many tests you pass. Once it is over, the backend also
  gives each player the code that the other one submitted.

### Setting it up

Besides what the desktop build needs, this takes Node 22, `uv`, `wasm-ld` (`brew install lld`), a Convex account and
a Daytona API key.

```bash
npm ci
blood pkg fetch
tools/build_web.py                            # also makes files that the backend needs, so it goes first
npx convex dev --once                         # makes a deployment, writes its addresses to .env.local
npx convex env set DAYTONA_API_KEY <key>
npm run dev:web                               # http://localhost:5173, in a browser with WebGPU
```

Run `npx convex dev` again after a change in `convex/`, and `tools/build_web.py` after one in Blood code, `resources` or
`sandbox/runner.py`.

| Setting | Where | |
|---|---|---|
| `DAYTONA_API_KEY` | Convex | Needed to run anything |
| `DAYTONA_RUNNER_IMAGE` | Convex | A Daytona snapshot with the compilers, such as one made from `sandbox/Dockerfile`. It has to run as root, or programs are refused. Without it they come from the image described in `convex/lib/sandbox.ts` |
| `VITE_CONVEX_URL`, `VITE_CONVEX_SITE_URL` | `.env.local` | The deployment that the page talks to. They are built into the page, and without them it looks for a backend on `127.0.0.1` |

An account can start 5 runs a minute and 100 a day, and all accounts together 1,000 a day. That last number is what keeps
the bill of Daytona down, as anyone can make another account. They are all in `LIMITS` in `convex/lib/protocol.ts`.
Days begin at midnight UTC. Raising a daily limit that has been reached only helps from the next one on.
All tests of a run together may take 2 minutes (`testBudgetMs`). Those that are left after that are not run and count as too slow.

To host the page, run `npm run build:web` with those two addresses set. `build/web` is then a static site of about 250 MB for
any web server, over HTTPS or on localhost.

The browser version cannot run programs offline, or read the interface to a screen reader.

## Building

Needs the [Blood](https://github.com/anomalyco/blood) 0.0.19 toolchain and Xcode.

```bash
tools/fetch_moltenvk.sh
blood pkg fetch
blood build app/rippope -o build/rippope
./build/rippope
blood test
```

`tools/check.py` runs everything that has to hold: types, tests, both builds, the backend, and which part of the code may use
which. The browser version and the backend need `npm ci` first.
CI runs the same, and `tools/check.py --hook` has git run the quick ones before each commit.

Run it from the repository root so it finds `resources`. Math is set in STIX Two, which ships with
macOS. If the build reports
`ptr type is only supported in -opaque-pointers mode` or cannot find `AudioToolbox.h`, an older
clang is shadowing Apple's. Put the system one first:

```bash
export PATH="/usr/bin:$PATH" SDKROOT="$(xcrun --show-sdk-path)"
```

## Developer mode

Launch with `--dev` to capture annotated screen regions while playing. Pass `--dev-dir PATH` to change the output folder from `build/feedback`.

1. Press Cmd+Shift+I or click **Inspect** in the top bar from the editor, dungeon map, debugger, or open **Preferences**.
2. Drag across the area you want to inspect.
3. Type a comment and press Cmd+Enter, or click **Save**. Press Escape to reselect or cancel.

Each saved note writes a folder under `build/feedback/<bundle_id>/` containing three files: `crop.png` holds the untouched Retina selection, `screen.png` holds the full window with a brass and ink border drawn strictly outside the selection, and `context.json` records the comment, geometry, overlapping panes, visible text runs, and active view state. `rippope` writes `context.json` atomically last on a background worker so incomplete folders are ignored.

Use `tools/review_feedback.py` to list bundles and send them to Gemini CLI:

```bash
./tools/review_feedback.py --list
./tools/review_feedback.py --latest
./tools/review_feedback.py --latest --interactive
```

Batch runs write sibling `review.md` and `review.json` files without modifying `context.json`, and skip bundles whose inputs have not changed. Pass `--apply` for `auto_edit` mode, `--model MODEL` to pick a model, or `--dry-run` to inspect the command and prompt without calling Gemini.

For headless captures, run `./build/rippope --dev-capture X,Y,W,H --dev-comment "Note text"` with optional `--dev-view editor|map|debug|prefs`, `--problem ID`, and `--dev-dir PATH`.

## Problems

Problems come in packs, one folder each in `tools/packs`, and are known by ids such as `cses/1068`.
`tools/build_pack.py` turns them into `pkg/content/packs_data.blood`; its first lines say what a pack holds. Each problem
names the checker that judges it, if more than one answer is right. The checkers are in `pkg/judge/checkers.blood`,
`pkg/judge/codeforces.blood` and `pkg/judge/codejam.blood`.

Large tests are made by the scripts in `tools/large`, a folder for each. `tools/build_large.py` runs them, has two right
solutions agree on the answers and packs each test into a file in `resources/large`, with a list of sizes, hashes and limits
in `pkg/content/large_data.blood`. Files and list are in git, so building the app needs none of this. `tools/prove_large.py`
has the game judge the right and the slow solutions. All test data together may take 100 MB; the build stops if it takes more.

Every problem has a rating on the Codeforces scale and topic tags. Those of Codeforces problems are the official ones, in
`tools/packs/codeforces/official.tsv`, which `tools/build_pack.py --fetch codeforces` gets again. CSES and Code Jam have no
ratings, so the ones in their `ratings.tsv` are estimates, and the game shows them with a `~`. For Code Jam,
`tools/rate_codejam.py` makes them from two things: how many solved the whole problem and how strong the field of that round
was, and what the reader who tagged the problem thought of it.

The statements of Codeforces problems are in `tools/packs/codeforces/statements.json`, which `tools/fetch_statements.py`
writes from [open-r1/codeforces](https://huggingface.co/datasets/open-r1/codeforces). Its formulas are rewritten as plain
text, and pictures are left out. The hidden tests are in `tools/packs/codeforces/tests.json` and come from the same place and
[CodeContests+](https://huggingface.co/datasets/ByteDance-Seed/Code-Contests-Plus), both licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Only small tests were taken, so a slow solution can pass here and
still time out on codeforces.com. CodeContests+ tests that known-right solutions fail were left out.

The rooms of Hope Brewery are problems of Google Code Jam, Kick Start, Code Jam to I/O for Women and the farewell rounds, from
2008 to 2023. `tools/packs/codejam/problems.json` has all 710 of them, which `tools/fetch_codejam.py` takes from the
[archive](https://zibada.guru/gcj/) that outlived the contest's own site. The hidden tests in `tests.json` are small ones from
the official data, which `tools/fetch_codejam_tests.py` gets, so a slow solution can pass here too. The topics
and the line about each problem in `tags.tsv` were written for this game by language models that read its statement and analysis.
`tools/build_pack.py --assemble-gcj` puts the pack together. Interactive problems, the few whose answers cannot
be judged here, and eight that practice rounds took over from earlier ones get no room, but their tags and ratings are kept. Four problems have placeholders for official answers, and
`tools/codejam_answers.py` solves those.

`tools/build_pack.py --fetch cses` gets the public task index again (IDs, titles, chapters and limits). The quest briefs
in `briefs.tsv` are written for this game, and each room links to its official statement. The inputs in `trials.py` are
made for this game too, and the answers come from the reference solutions in that file.

The CSES Problem Set is by Antti Laaksonen and contributors, licensed under
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

The Code Jam problems are by Google. Its own [archive of them](https://github.com/google/coding-competitions-archive), which has the
statements, analyses and test data of every round used here, is licensed under the
[Apache License 2.0](tools/packs/codejam/LICENSE). The statements here were turned into plain text, and only a
part of the tests was taken.
