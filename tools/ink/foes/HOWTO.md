# How a machine comes alive

The creature lives in its own file in this folder. `kit.py` has the solids, `bestiary.py` the shared joints, claws and posts, `draw.py` the
palette (`STUFFS`) and the drawing.

## The smallest creature that moves

    from kit import *
    from bestiary import joint

    REST = dict(arm=0.0, wheel=0.0, reel=0.0)

    def crab(**change):
        p = {**REST, **change}
        f = Foe()                                             # looks along -x, y = -1 is the near side, z up
        f.block("mahogany", (2, 1.6, 1), (0, 0, 1), bevel=0.05)
        with f.frame(move(-1, -0.9, 1.2), turn("y", p["arm"])):   # an arm swings about its shoulder
            f.beam("oak", (0, 0, 0), (-1.4, 0, 0.3), 0.2)
        with f.frame(move(0.4, -0.95, 1), turn("x", 90)), f.turning("z", p["wheel"]):   # a cog goes on by whole teeth
            f.gear("brass", 0.6, 0.12, teeth=12, spokes=4)
        for i in range(6):                                    # cards move up one place in the row
            with f.passing(move(-0.9 + (i + p["reel"]) * 0.3, 0, 1.7)):
                f.block("card", (0.26, 0.8, 0.04))
        return f

    def idle(i):
        return dict(wheel=i / 24 * 360 / 4, reel=i / 24, arm=4 * math.sin(i / 24 * TAU))

    FOES = {"crab": dict(make=crab, clips=dict(idle=idle), yaw=35, raised=8, room=(5, 5, 5))}

## What holds it together

- `make(**pose)` builds the whole creature; a clip function takes the frame number and returns the pose. Frames: idle 24, hit 8, strike 14, fall 16.
- The same solids, in the same order, with the same number of points in every pose. Hide a thing with `scale(1e-4)`, never by leaving it out.
- The pose of idle 0 is the one it is painted in. Hatching, wash, paper and shade are fixed to every solid as it stands there and travel with it.
  Something that does not move does not change by a single dot.
- `f.frame(turn(..))` carries marks and shade round with the shape: right for limbs.
  `f.spinning(axis, deg)` carries the marks but leaves the light where it is: right for wheels that go round fully in a loop, drums, rolling shuttles.
  `f.turning(axis, deg)` leaves both where they are: right for wheels that go on by a few teeth. With four spokes and twelve teeth a quarter
  turn looks like none. `f.passing(..)` is for rows whose members move up one place; build them alike. These three do not go inside each other
  and throw no shadow on the rest.
- hit and strike begin and end in the pose of idle 0, fall begins there. `room=(left, top, right)` keeps dots of 576 free around that pose.

- Colors that only one creature has go into its entry as `stuffs=dict(name=stuff(wash, ink, ..))`. A variant that differs only in color is the
  same creature with other `stuffs`, see `wraith_white` in wraith.py. Every name also has to stand in `MODULES` in bestiary.py.
- The app moves a creature half the way to the hero when it strikes, so its weapon has to reach the left edge of the sheet in strike 07.
- End a `lathe` profile on a wide flat disc at a small radius that something covers, not at 0: the slivers around the middle can get small circles.

## Drawing

    D="uv run --with numpy --with pillow tools/ink/foes/draw.py"
    $D crab --check                                    # poses fit together, nothing leaves the sheet
    $D crab --look --draft                             # in the hall beside a hero, real size and large
    $D crab --clip strike --frame 0 3 7 --look --draft # the same for single frames
    $D crab --clip strike --strip --draft              # all frames beside each other in one picture
    $D crab --clip idle hit strike fall                # all frames of the clips
    $D crab                                            # the standing picture

Pictures are put in place whole, so a drawing that is stopped leaves no empty file. `--missing` draws only what is not there yet or is empty.

The backdrop of `--look` is the finished hall, ../battle/arena.webp. The arch behind the enemy is its darkest part, so dark iron needs a light edge.

## Into the game

`foes.tsv` says which creature lives in which machine. `python3 tools/foe_table.py tools/ink/foes/foes.tsv --art tools/ink/battle` turns it into
app/rippope/foe_designs.blood and says which pictures are missing. BESTIARY.md and foes_plan.tsv are the plan for the machines still to come.
