# rippope

A code editor for competitive programming, disguised as a game in Victorian London. The city is a map of 2,603 problems, and
each of them belongs to a machine in one of its buildings. When you run your solution in C++, Python, Rust or
[Blood](https://github.com/anomalyco/blood), your hero fights that machine, one blow for each test. It is a native macOS app, written in
Blood, and also runs [in a browser](#in-a-browser), where two players can duel over the same problem.

![From a machine in the Red Hook Textile Factory into its room, where a Rust solution is typed and run, and Ruslan beats the Millstone Snail](docs/media/demo.webp)

*From the map into a room: CSES 1068 (Weird Algorithm) solved in Rust. The last part is enlarged.*

## The city

![The map of London by day, with labels on the Hope Brewery, Big Ben Clockworks, the Thames Citadel and the other buildings](docs/media/city.webp)

There are 15 buildings, drawn in ink and wash by day and by night. Auto in the preferences follows your clock: day lasts from 7:00
to 19:00. A building is cut open to show its floors, with a lift beside them and eight machines on each. A machine
holds a handful of problems of about the same difficulty, up to 28 in the brewery. Problems get harder from floor to floor, except that the
basements of Red Hook go by topic. Nothing is locked.

![The Red Hook Textile Factory cut open: the lift on the left, and a card for every machine with its topics and ratings](docs/media/building.webp)

| Problems | From | Where |
|---|---|---|
| 8 | Written for this game | Ground floor of the Red Hook Textile Factory: first steps in a language |
| 400 | [CSES Problem Set](https://cses.fi/problemset/) | The ten basements below it |
| 1,200 | [Codeforces](https://codeforces.com/problemset) | Twelve buildings, most with a topic each, such as dynamic programming in Big Ben Clockworks. The Thames Citadel has the hardest of every kind |
| 656 | Google Code Jam and Kick Start | Hope Brewery |
| 339 | [Meta Hacker Cup](https://www.facebook.com/codingcompetitions/hacker-cup) | Loving Cup Pottery |

All rooms but six have tests that run with Cmd+Enter. Problems with several correct answers are verified by a checker, and
both the time and the memory limit are enforced. Most tests are small, so outside the [173 rooms with a large one](#test-cards)
a slow solution can pass here and still time out on the problem's own site. The six are interactive problems of CSES, in which a program
talks to a judge: submit those on cses.fi and mark the room cleared once it is accepted.

| Key | Action |
|---|---|
| Cmd+M | Open or close the map |
| 1, 2 | The building, all of London (map) |
| Up / Down | Take the lift a floor up or down (map) |
| Left / Right, Enter | Go to the problem before or after, enter its room (map) |
| Page Up / Page Down | Go ten problems back or on in a machine with many (map) |
| Shift+Left / Shift+Right | Go to the machine before or after (map) |
| Cmd+Enter, Cmd+. | Run the tests, stop them |
| Cmd+S | Save now |
| Cmd+F / Ctrl+F | Find in code (Cmd+G / F3 for next match, Ctrl+H / Cmd+Opt+F for replace) |
| Ctrl+Space | Trigger inline symbol completion and docs |
| Cmd+Shift+D | Open or close the debugger |
| Cmd+Shift+F | Format code |
| Cmd+, | Preferences: language, code colors, city light, sound, card motion, line numbers, code assist |

## Test cards

![A solution that is right but too slow: nine gems of the last row are green, the tenth is red, and its card says when it was stopped](docs/media/test-cards.webp)

Tests are playing cards. Samples lie face up; hidden tests are small cards in the rail above them, face down. A run scores
them one at a time in step with the arena: matching numbers turn green, the rest get a red cross, and
each hidden card turns over. Hidden answers are scored the same way with their numbers smudged, and long
ones show only their beginning. Cards turn over as their tests finish, so a slow test holds up only itself. The rail holds a gem for every
test, ten at a time, which lights when its card passes and cracks when it fails. After the fight, click a hidden card to see its details. Preferences has a switch
that holds the cards still, which also lets the app idle.

In 173 rooms, 153 of them from CSES, the last test is a large one, which a program that is right but slow cannot finish in time.
It runs only if all others pass. If it is too slow, its card says so, as in "Right so far, but too slow: stopped after 2 s with
200,000 numbers." Only the desktop app has these tests; duels are judged without them.

A room is cleared by passing every test but the large one, which decides about the points. Whoever fails it clears the room
without any, and the card of the large test says how fast a good solution is. Whoever passes it gets a score for speed, from 50 to
100 points. It compares the program with a good solution **in the same language**: up to a quarter slower than that is 100 points,
just inside the time limit is 50, and in between every doubling of the time costs the same. The card of the large test says how
the score came about, and the room keeps the best one. Rooms without a large test have no score, because their tests take a few
milliseconds and say nothing about speed. Where a good solution in a language needs more than 40% of the time limit, which happens
with Python, that language gets a longer limit in that room: two and a half times what the good solution takes.

On the desktop a program's time is the time the processor works for it, so a busy computer does little harm, and a slower computer
than the one the limits were set on gives up to four times as much. The score allows for a slower computer in the same way. A very
busy one can still cost a program that writes line by line some points, but the best score stays. A program that only waits is
stopped as well.

## Debugger

![The debugger at the last step of Loom Greeting: the input, the output, and the text "Ada" on a conveyor](docs/media/debugger.webp)

Debug runs the code in the editor on a sample and replays it as a factory. It never judges the code or
clears a room. Every variable is a machine: numbers sit on dials, arrays and queues ride conveyors, stacks
fill a silo, heaps hang as trees, and sets, maps, records and grids get racks, drawers and shelves. When a
line uses one variable to change another, the value travels between them as a parcel. Little flags mark the
variables that index an array, and a bright frame shows what the next line will touch.

| Control | Action |
|---|---|
| Space | Play or pause |
| Left / Right | Step back or forward |
| F10, F11, Shift+F11 | Step over, into or out of a call |
| Home / End | First or last step |
| Click a machine | Watch its variable, or stop watching it |
| Click a line of code | Run on to the next time it is reached |
| Scroll the code sideways, or Shift + mouse wheel | See the rest of long lines |
| Drag the right edge of the code | Make its panel wider or narrower; double-click to fit the longest line, or to go back |
| Esc | Back to the code |

Watched variables list every change, with buttons to jump between them; "Stop on change" pauses playback at
each one. Besides the samples, the sidebar has an editable test input box for custom `stdin`.

It follows C++, Python, Rust, and Blood, up to 3000 steps. The whole run is recorded first, so stepping back costs
nothing. Python is traced by the interpreter. C++, Rust, and Blood are rewritten by the instrumenters in
`resources/debug/` to add a recording call to each statement; none need special permissions.
Large preallocated arrays and vectors (such as `MAXN` buffers) are fine: only the slots your program uses count toward the 511-element limit (at 512 elements the factory jams while keeping earlier steps playable), scattered use is shown as index → value, and `sort` comparators are not stepped into.

## Heroes and creatures

![Ca++erine against the Hop Goblin, Perry Thornberg against the Millstone Snail, Ruslan against the Mash Hippo, and Kit Langton against the Night Porter](docs/media/arena.webp)

The arena under the tests replays each run as one exchange per test. The language decides who fights: Ca++erine for C++,
Perry Thornberg for Python, Ruslan for Rust and Kit Langton for Blood. Against them stands the machine that the problem belongs to, come alive.
There are 424 machines and 137 drawings of creatures, so some share one. In the last room of a floor the creature is larger, and on some floors
a boss of its own.

The city, the arena and everyone in it are drawn by `tools/ink`, a renderer in Blood that turns 3D models and paintings into pen lines and thin washes; its
[README](tools/ink/README.md) explains how. The city is modelled in Blender by the scripts in `tools/blender`. The heroes are paintings, generated with
Higgsfield and kept in `resources/sprites/src`, that `tools/ink/heroes` cuts into layers and inks. The creatures are modelled in Python in `tools/ink/foes`.
`tools/ink/foes/foes.tsv` says who lives where, and `tools/foe_table.py` turns it into `app/rippope/foe_designs.blood`.

The finished pictures are in `tools/ink/final` (the city) and `tools/ink/battle` (the arena). The game looks there first, and then in
`resources`, which has the signs on the map and older art that steps in where a drawing is missing. `tools/build_sprites.py` and
`tools/build_props.py` baked the older heroes, creatures and scenery. Only the hero of the language in use, the creature of the open
room and nine older creatures are kept in memory (`app/rippope/wardrobe.blood`).

Headings and buttons are set in [Grenze](https://github.com/Omnibus-Type/Grenze) (SIL Open Font License,
see `resources/fonts/Grenze-OFL.txt`), code in [Fira Code](https://github.com/tonsky/FiraCode) and math in the browser in
STIX Two (both under the same license, see `resources/fonts/FiraCode-OFL.txt` and `web/fonts/STIXTwo-OFL.txt`). Themes change the code colors only; the rest of the interface
keeps the game's palette, defined in `app/rippope/theme.blood`.

## Saving

The desktop app keeps everything in `~/.config/rippope` as plain files, named by problem and language
([in a browser](#what-leaves-the-browser) it is the browser's storage and your account):

| | |
|---|---|
| `drafts/cses/1068.cpp` | The newest code, passing or not |
| `solutions/cses/1068.cpp` | Code that passed, which the right-hand panel can load back. Marking a room cleared by hand keeps its code too |
| `cases/cses/1068.json` | Tests you added yourself |
| `progress.txt` | Cleared rooms, best times, best scores and preferences |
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
- A new language is a spec in `pkg/lang/specs.blood`, a hero in `app/rippope/sprites.blood`, and a tracer in `pkg/judge` if the debugger supports it. The
  browser version needs it in `LANG_CAPABILITIES` in `convex/lib/protocol.ts` too.
- Another creature for a machine is a line in `tools/ink/foes/foes.tsv`.

## Drawing

Blood's `ui` lays out the interface, handles input and serves accessibility, but it draws nothing: `pkg/render`
takes the frame it encodes and draws it with [bgpu](https://github.com/Joseluk/bgpu), Blood's port of wgpu.
Everything goes through one pass in linear light, so the panels, cards, letters and painted art share the same
lights: two lamps above the window, every flame on screen, the glowing buttons and the caret.

A surface says what it is made of with `render.made_of(color, .Stone)`; the palette in `theme.blood` does it for
most of them. The material travels in the last thousandths of the color's alpha, because `ui` has no field for it.

bgpu has no Metal back end yet, so it runs on Vulkan through [MoltenVK](https://github.com/KhronosGroup/MoltenVK).
`vendor/bgpu` is a copy with three small changes, listed in its README.

## In a browser

It is the same app: `app/web` compiles it to WebAssembly, and `web/src` gives it a page, with accounts and duels. A click on the
Duelling Amphitheatre on the map finds a rival; both get the same problem, and the first to pass every test wins.
[docs/duel_arena.md](docs/duel_arena.md) says how that works. bgpu cannot draw in a browser yet, so `web/src/engine/renderer.js`
repeats the passes of `pkg/render/renderer.blood` on the browser's WebGPU with the same shaders. Change one and the other
has to follow; the same goes for the text rules in `web/src/engine/text.js` and `host_mac.m`.

The backend in `convex/` runs on [Convex](https://convex.dev). It keeps the accounts, saves and duels, and has programs
built and run in [Daytona](https://www.daytona.io) sandboxes, all four languages and the debugger included. The backend
compares the answers with the same code as the desktop app, `pkg/judge`, which `app/grader` compiles to WebAssembly.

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

Needs the [Blood](https://github.com/anomalyco/blood) 0.0.19 toolchain and Xcode. Your solutions are built and run with the `clang++`, `python3`,
`rustc` and `blood` on your computer.

```bash
tools/fetch_moltenvk.sh
blood pkg fetch
blood build app/rippope -o build/rippope
./build/rippope
tools/check.py tests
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

1. Press Cmd+Shift+I or click **Inspect** in the top bar from the editor, map, debugger, or open **Preferences**.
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
`tools/build_pack.py` turns them into `packs_data.blood`, `trials_data.blood` and `cses_trials_data.blood` in `pkg/content`; its first lines say what a pack holds. Each problem
names the checker that judges it, if more than one answer is right. The checkers are in `pkg/judge/checkers.blood`,
`pkg/judge/codeforces.blood`, `pkg/judge/codejam.blood` and `pkg/judge/cses.blood`.

Large tests are made by the scripts in `tools/large`, a folder for each. `tools/build_large.py` runs them, has the right
solutions in C++, Python and Rust agree on the answers and packs each test into a file in `resources/large`, with a list of sizes,
hashes, limits and the times of those solutions in `pkg/content/large_data.blood`. Those times are what scores are held against, and
`tools/build_large.py --par` measures them. Blood has the time of the Rust solution where it has none of its own, as the two are
equally fast. Files and list are in git, so building the app needs none of this. `tools/prove_large.py`
has the game judge the right and the slow solutions. All test data together may take 100 MB; the build stops if it takes more.

Every problem has a rating on the Codeforces scale and topic tags. Those of Codeforces problems are the official ones, in
`tools/packs/codeforces/official.tsv`, which `tools/build_pack.py --fetch codeforces` gets again. CSES, Code Jam and Meta Hacker Cup have no
ratings, so the ones in their `ratings.tsv` are estimates, and the game shows them with a `~`. For Code Jam,
`tools/rate_codejam.py` makes them from two things: how many solved the whole problem and how strong the field of that round
was, and what the reader who tagged the problem thought of it. For CSES, Claude Opus 5.6 rated every problem twice from its
statement alone, without its name, by placing it among Codeforces problems of known rating, and the mean counts. On 60 Codeforces
problems rated the same way it was off by 55 on average, though it may have known some of them. For Meta Hacker Cup, `tools/rate_hackercup.py` has no solve counts, so it goes
mostly by readers: language models that worked out each problem without knowing its round. They were measured on Codeforces
problems put among the others, and after a correction were 110 points off on average. The round and the problem's place and points in it count for the rest.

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

The rooms of Loving Cup Pottery are the 339 Meta Hacker Cup problems: the qualification or practice round and every
later round of each year from 2011 to 2025. `tools/fetch_hackercup.py` takes their statements, limits and samples from
the official archive, and `tools/packs/hacker_cup/problems.json` keeps them. Their tags come from the same readers as
their ratings, and `readers.tsv` has what each reader made of each problem. The briefs are the first words of the
statements. `tools/build_pack.py --assemble-hc` puts the pack together. The only tests are the samples. Float answers
use the game's close checkers; other special judges keep their sample answer, as their rule is not implemented here.

`tools/build_pack.py --fetch cses` gets the public task index of CSES again (IDs, titles, chapters and limits). The statements in
`tools/packs/cses/statements.json` are the official ones, rewritten for this game by language models so that a room can be solved without
opening another page: terms are explained, pictures put into words, and the samples, which are the official examples, worked through. The
hidden tests in `tests.json` are made for this game too. Two programs that solve the problem in different ways agree on
4,601 of their 4,970 answers; the other tests are too large for the simpler program, and the two were compared on small random inputs instead. Each
problem has at least three plausible wrong programs that its tests catch. More tests come from `trials.py`, whose reference solutions
answer them. Then another agent, which had not seen any of this, solved each room from its text alone, with the game as the judge.

### Problem attribution

The [CSES Problem Set](https://cses.fi/problemset/) is licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
[Its authors](https://cses.fi/about) are:

- Main developers: Antti Laaksonen, Roope Salmi and Topi Talvitie
- Other contributors: Matias Lahti, Henrik Lievonen and Mikko Sysikaski

The changed statements and the tests in `tools/packs/cses` are under the same license, which rules out commercial use
([notice](tools/packs/cses/LICENSE.md)). Every CSES room names the authors, the license and the changes below its statement.

The Code Jam problems are by Google. Its own [archive of them](https://github.com/google/coding-competitions-archive), which has the
statements, analyses and test data of every round used here, is licensed under the
[Apache License 2.0](tools/packs/codejam/LICENSE). The statements here were turned into plain text, and only a
part of the tests was taken.
