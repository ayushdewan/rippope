# How a hero is inked, cut, posed and animated

A hero is a paper puppet. Each large painting (resources/sprites/src/<hero>/tier1_*.png, 688x1024) is cut into a few layers, every layer
is inked ONCE by the program, and a frame only bends and moves the inked layers. Lines, hatching and paper belong to the body, so
they cannot crawl. Never draw a frame from the old videos.

    D="uv run --with pillow --with numpy tools/ink/heroes/draw.py"
    $D perry idle combat --sheet --film         # frames, contact sheets (old above new), films (old beside new)
    $D perry combat --frames 3,4,5              # a few frames only
    $D perry --look cast             # the painting with a ruler, joints, bones and outlines; --look cast:150,180,300,260 enlarges x,y,w,h
    $D perry --layers cast           # the inked layers pulled apart

Frames go to build/ink/heroes/out/<hero_>idle_00.webp (260x320) and to 2x/ in that folder (520x640), or to `--out`; sheets, films and rulers go
to build/ink/heroes/work/<hero>/. A clip takes about 3 s; inked layers are kept and made again only when something about them changes.
The finished frames of 520x640 are in ../battle. perry/hero.py is the example to start from.

## hero.py
    from puppet import *
    PREFIX, SOURCE = "ruslan_", "ruslan"       # Catherine: "" and "" ; the folder of the paintings in resources/sprites/src
    DRAWINGS = {"idle": Drawing(...), "cast": Drawing(...), "hurt": ..., "victory": ...}
    CLIPS = {"idle": idle, "combat_enter": ..., "combat": ..., "failure": ..., "celebrate": ...}   # functions that return the frames
    SINGLES = {"tier4_idle": {"detail": [outline, ...], "ink": {...}}}    # optional, for the seven single pictures
                                               # "clear": [outline] removes grey clouds left of the old background
                                               # "picture": "parts/single/tier1_cast.png" inks this cleaned copy (same size as the painting) instead

Draw one Drawing for every key pose: tier1_idle, tier1_cast, tier1_hurt, tier1_victory. They are different paintings of the same person, so
expressions and big poses come from there, and a clip changes from one drawing to the next in its fastest frame.

### Drawing(name, source, foot, joints, layers, size=1.0, parent={...})
- `foot`: the place in the painting that stands on the ground in the middle between the boots (y = the lowest sole). Hips should end up at
  about the same place in all drawings.
- `size`: makes the head as large as in the idle drawing. Compare hat to chin; tier1_victory is painted smaller for all heroes (1.16 to 1.26).
- `joints`: name -> place in dots of the painting. Standard: hips chest neck head (top of it), sh_ el_ ha_ (shoulder, elbow, hand), hip_ kn_ an_ to_
  (hip, knee, ankle, toe), each with l or r for the left and right OF THE PICTURE. Give all of these. Add your own for weapon, props, cloth, hair.
- `parent`: what your own joints hang on, `dict(tip="ha_r", butt="ha_r", scarf1="neck", scarf2="scarf1")`. Without one a joint floats free.

### Layer(name, area, bones, ...), listed from FRONT to back
- `area`: list of outlines (lists of places in the painting). Exactly one layer has none and takes all that is left (the body). Layers after it are
  behind it. Where outlines overlap, the layer nearer the front gets the dots. Only be exact, within 2 dots, where parts touch; the black
  contour goes with the part in front. In the air be generous.
- What a layer hides of those behind is filled in by itself (color, not lines). `under=[outline]`: the part goes on there although a layer in
  front hides it, such as the upper arm behind a collar.
- `picture="parts/x.png"` instead of `area`: a ready part, not inked, straight alpha, 688x1024. If you use pictures, use them for all layers.
- `spare=True`: only drawn when swapped in (heads, hands).
- `bones`: what bends the layer, `"el_l-ha_l"` between two joints or `"drum"` for one alone. Ready lists: BODY (default), TORSO, ARM_L, ARM_R, LEGS;
  add cloth, `BODY + ["hips-tl0", "tl0-tl1"]`. One straight bone keeps a weapon stiff. No weights to paint: a place follows the bones near it.
- `detail=[outline]`: small marks are kept as painted. Use it for checks and other sharp two-tone patterns, which the wash would blur. Bright small marks survive by themselves. `ink={"wide": 0.3}`: options of the hand.
  Otherwise leave the hand alone: it is tuned for all four heroes together.
- Eyes are found by themselves: a strong color beside black lids, on or next to skin. They keep iris, white and highlight. If one is missed, or the
  eye is a layer without skin around it, put `detail=[outline]` around it.
- Outlines and overlaps get a broad black pen (`bold`, 1.4) wherever the painting has a dark line itself; a plain cut gets none. It goes lightly on hair
  and leaves bright rims. Too heavy on a small part: `ink={"bold": 0.7}`; 0 turns it off.
  Kit's curls closed up at 1.4: his head layers use 0.75, his single poses 1.0. Hatching on glass looks like cracks: `ink={"wide": 0}` there.
- Orange cloth that turns red: `ink={"vivid": 1.0}`.
- The head (hat, hair, face) is a layer of its own with one bone, `["neck-head"]`, or swinging arms squeeze the face.
- Cut off what turns by itself: the weapon with the fist around it, floating things, the glow behind them, an arm that moves far. Coat, legs and
  small arm movements can stay in the body.

### Poses: world units, (0, 0) between the boots, x right, y DOWN, head at about -300. One unit is one dot of a 260x320 idle frame
    p = CAST.pose()                          # as painted
    p.shift("hips", dx, dy)                  # moves it and all that hangs on it; the feet stay and the knees bend by themselves
    p.turn("chest", degrees)                 # clockwise about what it hangs on; p.turn("tip", 30, about="ha_l")
    p.reach("ha_r", x, y, follow=1.0)        # puts a hand somewhere, bends the elbow; follow=0 keeps the weapon's angle
    p.stretch(1.04, 0.95)                    # squash; p.fade("glow", 0.5); p.hide("drum"); p.swap("head", "head_laugh")
    between(a, b, 0.4)                       # drawing of a, 40% on its way to pose b: use at the change from one drawing to another
    trail(poses, [["tl0", "tl1", "tl2"]], stiff=90, damp=8, seconds=0.048, loop=True)     # cloth and hair lag and swing, for a whole clip
    track(i, (0, 0), (2.6, -24), (4.2, 44, gather), (14, 0))       # keys: time, value, how it gets there (soft, quick, gather, over)
    wave(t, 2, late=0.1)                     # -1..1, whole turns, so that a loop closes
A frame is a pose, or `Frame(Smear(arc(...)), pose, pose2)` from back to front. Smear is one brush stroke for a weapon too fast to see.

## The clips (frames, ms each, enlarged by the game)
| Clip | Frames | ms | x | What the game does with it |
|---|---|---|---|---|
| idle | 20 | 200 | 1.00 | loops. Feet planted, small and slow: steps of 5 a second show |
| combat_enter | 12 | 30 | 1.15 | idle 00 to combat 00; also played backwards to leave the fight |
| combat | 16 | 48 | 1.15 | loops while waiting, and once per passed test (0.16 to 0.85 s): the blow leaves at frames 3-5, lands at frame 8 |
| failure | 20 | 90 | 1.15 | 00 = combat 00; 09 = the worst moment, held; 05-09 is played back and forth for the next failure; 19 = idle 00 |
| celebrate | 20 | 90 | 1.30 | 00 = combat 15; 09 = the height of joy; 19 = idle 00 |
- Joins: use the same pose function for both sides of a join, then they match exactly. draw.py takes care of the enlargement.
  Mind `trail`: a pose out of a trailed loop has its coat in full swing. Take the frame from the finished clip (`combat()[0]`) and leave the first and last
  frame out of the next clip's trail. play.py prints how much every join jumps.
- Nothing may turn back on every frame: at 90 ms that trembles. A laugh or a pump of the fist takes 4 to 5 frames.
- Stay inside: x from -148 to 148 and y down to -360 in enter, combat and failure; -128 to 128 and -314 in idle; -167 to 167 in celebrate.
  The game's pane ends at y = -357 in every clip: what is higher is not seen (the old victories were cut off there too).
- With the old frames the staff's bolt starts at (71, -220) and the hand's at (71, -160), in world units. With these frames it starts
  where `inked_blow` in app/rippope/run/anim.blood says, so change it there when a blow changes. The foe stands from about x = 100 on.
- Act: draw back, strike, hold, recover. Fast is 2 frames, not 6. Each hero has their own way of moving.

## Size of the frames: 520x640, for all four
On screen a frame is 452 dots high in idle, 520 in combat, 588 in celebrate (226 points at 2x, times the clip's enlargement). 260x320 is enlarged 1.4 to
1.8 times and blurs the pen; 520x640 is never enlarged. In memory: 1.33 MB a frame, 126 MB for the 95 pictures of one hero, against
126 MB for all four at 260x320 before. So the game loads only the current hero.

## Check before you call it done
- `still.py PREFIX idle --out DIR` (beside draw.py) compares the calm of old and new. Crawl should not be above the old one: keep the legs still,
  one breath per loop, steps below one unit a frame. `play.py PREFIX --out DIR --hall tools/ink/battle/arena.webp --to DIR` plays whole fights.
- An arm that moves far needs its own layer, or it tears the coat.
- Watch the film, and look at single frames at 100% for seams, scraps left at cuts, and lines doubled at joints.
- Judge over the ink hall, `--hall tools/ink/battle/arena.webp`: dark coats and thin staffs must stand out from the stone.
- The same person as in the painting: face, costume, weapon.
