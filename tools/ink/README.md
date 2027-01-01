# The city in ink and wash

`ink` draws the city that the Blender scripts model by hand: pen lines, hatching and thin washes on paper, by day and by night. It reads
exported geometry and a palette and writes a PNG. Blender is only needed to export the scenes, and nothing is ever painted over a render.

## Drawing the pictures

    B="/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python"
    $B tools/blender/export_ink.py -- build/ink/scenes        # all scenes, or name some: london redhook b02 ch01. Once, and after a model has changed
    uv run --with pillow tools/ink/draw.py                                            # all of them, by day and by night
    uv run --with pillow tools/ink/draw.py --large                                    # london_atlas again, twice as large

`draw.py` builds the program if `build/ink/ink` is missing (`tools/ink/build.sh` builds it again after a change) and writes to
`build/ink/pictures`, or to `--out`. The options of every picture are in its table `PICTURES`. The files have the names that the game
loads: `<name>.webp` for day and `<name>_night.webp` for night. Copy them to `final` to have the game show them. `resources/props` keeps the
Blender pictures, because `tools/ink_check.py` compares with them.

| Picture | Scene | Pixels |
|---|---|---|
| `london_atlas` | `london` | 2880x1800, opaque; 5760x3600 with `--large` |
| `cutaway_arena` | `amphitheatre` | 2048x1600 |
| `cutaway_shell`, `cutaway_z0`, `cutaway_b01`, `cutaway_lift` | `redhook`, one collection each | 2048x1600, 2052x720, 2052x675, 360x720 |
| `cutaway_b02` to `cutaway_b10` | `b02` to `b10`, the other basements | 2052x675 |
| `cutaway_ch01` to `cutaway_ch14` | `ch01` to `ch14`, the districts; Kew also needs `ch05_glass` | 2048x1600 |

The largest took 35 seconds and 2 GB of memory on an M1 Pro. The same input gives the same picture, byte for byte.

For a quick look, run the program itself; the options are explained at the top of `src/main.blood`. `--fine 1` is a draft, `--part x,y,w,h`
draws a piece, `--step NAME` shows one step alone, and `--ask x,y` says which object stands at a place.

    build/ink/ink build/ink/scenes/redhook cutaway_z0 tools/ink/palettes/inkwash.tsv,tools/ink/palettes/redhook_day.tsv out.png --clear --only RH_Floor_Z0 --hold RH_Shell

## Checking them

    uv run --with pillow --with numpy tools/ink_check.py cutaway_z0 build/ink/pictures/cutaway_z0.webp
    uv run --with pillow --with numpy tools/ink_check.py cutaway_z0 build/ink/pictures/cutaway_z0.webp --night build/ink/pictures/cutaway_z0_night.webp

The first says whether everything stands where the game expects it, the second whether day and night can fade into each other. Of the
basements and districts the first turns down eleven. In most the cut-out differs: the pen is thinner than the old outlines, so small gaps such as
those between Kew's glazing bars are open now, and in `b04` and `b10` it closes hairline slits. `b02` and `b05` have one tile of floor each that
measures 2 to 3 pixels off and lines up by eye, and in `ch01` smoke touches the upper border, as it did before. No corner or side of a building
is more than 0.8 pixels from its old place. Hope Brewery, `ch13`, and Loving Cup Pottery, `ch14`, pass both.

## How it works

No light is ever shown. It only decides where the pen and the brush go.

1. `scene` reads the model, `bvh` sorts it, and `view` looks once through every dot of the sheet: how far, facing where, which triangle.
2. `patches` divides the sheet into faces and finds the borders between them. What is too small for a line gets none.
3. `light` works out how dark each dot is: sun or moon, sky, the lamps of rooms, and by night whatever shines. `room` finds the people and the
   backs of rooms in a house cut open.
4. `hatch` turns darkness into lines that lie on each surface and grow fatter in the shade (`strokes` follows them). `marks` adds slates,
   bricks, pebbles, leaves and faces. `outline` draws the contours.
5. `wash` lays the colors in thin glazes, and `ink` puts the lines on top.

Day and night share their outlines, since the weight of a line always comes from the day's sun. So a night picture must be given the options
of the day's; `--night`, `--moon`, `--glow`, `--windows`, `--shine`, `--indoor` and `--lamplit` only add to them. `draw.py` sees to that.

## Palettes

`palettes/inkwash.tsv` is the day and `inknight.tsv` the night, for every scene. The columns are the wash (sRGB), the ink (sRGB), how strong the
wash is, how much of the shading is hatched, and the weight of the line. The wash is light let through onto the paper, so give it lighter than the
color you want to see. A row is named after a material, or

- `=<object>` for one object only, such as `=CM_BigBen_limestone`
- `*` for whatever has no row
- `@paper`, `@shade`, `@deep`, `@cross`, `@highlight`, `@back`, `@lamp`, `@smog` for the whole sheet, see `Mood` in `src/look.blood`

`<scene>_day.tsv` and `<scene>_night.tsv` hold the rows that one scene has differently. The columns for hatching and line must be the same by
day and by night, or lines show twice while one picture fades into the other.

## Adding a picture

1. Give `tools/blender/export_ink.py` the scene, or a view in an existing one, with the camera, size and crop of the picture it replaces.
2. Add a row to `PICTURES` in `draw.py`. A cut-out needs `--clear`. For a layer, `--only` names its collections and `--hold` those that stand in
   front of it but belong to another layer. Set `--pen` so that lines are as wide as in the layers it will lie on.
3. For another building cut open, start from the options in `CUT`; `--house` and `--people` treat the backs of its rooms and its people.
4. Draw it, look at it at full size, and only then change colors, in a `<scene>_day.tsv` and `<scene>_night.tsv` of its own.
5. Run both checks.

## Creatures that move

The enemies of the fights are machines that have woken up. Each has a file in `foes`, a function of its pose, and needs no Blender:

    uv run --with numpy --with pillow tools/ink/foes/draw.py loom                      # the standing picture
    uv run --with numpy --with pillow tools/ink/foes/draw.py loom --clip idle strike   # every frame of these clips
    uv run --with numpy --with pillow tools/ink/foes/draw.py loom --look               # in the hall beside a hero, to judge it

They are drawn with `ink --figure`, see `src/figure.blood`. The city finds its lines on the sheet, which would crawl from frame to frame. Here
every stroke, wash and grain of paper belongs to a place on the creature as it stands at rest, and `foes/kit.py` writes these places to
`marks.bin`. What does not move is the same in every frame, to the dot, and a wheel takes its strokes round with it.

`foes/HOWTO.md` says how to make one, and `foes/BESTIARY.md` plans those that are still missing. `foes/foes.tsv` says who lives in which machine;
after a change run `python3 tools/foe_table.py tools/ink/foes/foes.tsv` and build the app again.

## Heroes

The four heroes are paper puppets: each painting in `resources/sprites/src` is cut into layers, every layer is inked once, and the frames bend
and move the layers, so no line crawls. `heroes/HOWTO.md` explains it.

    uv run --with pillow --with numpy tools/ink/heroes/draw.py perry --out build/ink/heroes/out

## The hall

The hall of the fights, its flames and the chests:

    uv run --with pillow --with numpy --with "shapely>=2.1" tools/ink/stage/draw.py --out build/ink/stage

## The finished pictures

`final` holds the city by day and by night, `battle` the hall, the heroes and the enemies. The desktop app looks there before it looks in
`resources` (`art_folders` in `app/rippope/props.blood`), and `tools/build_web.py` packs them for the browser. To try out others:

    RIPPOPE_ART=$PWD/build/ink/pictures ./build/rippope

## Where it comes from

The way of drawing, and part of the code, comes from [gothic-world](https://github.com/kevintngo/gothic-world) by Kevin Ngo, under the MIT license
in `LICENSE-gothic-world`. Of the files in `src`, `geo`, `bvh` and `strokes` are nearly as they were there; `ink`, `hatch`, `outline` and `wash` are
adapted; `patches`, `view` and `light` hold single pieces of it. Each says so in its first lines. `scene`, `look`, `main`, `marks` and `room` are new.
