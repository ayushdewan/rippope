# The machines of the city and who lives in them

The city has 376 machines on 47 floors. They have 354 different names and hold 1,608 problems, 408 of them in Red Hook. Six designs came first. This plan adds 30, of which the Grandfather is made in his `flatbed` variant, so 36 bodies cover everything. Of the 354 names, 299 fit well, 47 fairly and 8 loosely.

**All 30 are drawn**, with the 62 variants that section 3 says to make first, the 17 bosses of section 4 and the 23 pictures of the Hope Brewery. Every
one of the 424 machines, the 24 each of the brewery and the pottery included, has a creature in ink, so the nine old ones only step in where a picture is missing. 129 of the 287 names that
want a variant have it. For the others `foes.tsv` names the plain body or the variant that comes closest, and 16 of the 47 floors still show one picture in
two rooms, 15 of them because this plan gives both rooms the same one. `foes_plan.tsv` says for every machine which picture it should have in the end.
Next are the other variants of section 3, and *web* of the Mangle Toad, who should hold the last room of Fleet Street 2.

What shaped the plan:

- **The six alone are not enough.** They cover 211 problems, and only 54 of the 408 in Red Hook. The lens is almost absent there.
- **The first two enemies anybody meets** are in the Warping Mill and the Sizing Frame. With looms in both, six of the eight rooms on G would be looms, so the Spinning Jenny and the Mangle Toad live there.
- **The last room of a floor is always its eighth machine**, which is seldom the grand one: a mangle, a pair of scales, a sofa. Section 4 therefore puts the boss of the floor's grandest machine there.
- **Things that are not machines have three answers.** What lies in a heap gets the mole, what is carried gets the stevedore, and a place where somebody sits or stands gets the Invisible Hand.
- **Pictures are heavy, variants included.** One creature has 62 moving frames. The 57 frames of tank engine, press and still that exist so far average 32 KB, which makes 2 MB a creature: about 105 MB for 36 bodies and 17 bosses, and another 350 MB if all 176 variants were made. The whole sprites folder is 167 MB today. Section 3 says which variants are worth it first.

Numbers come from `pkg/campaign` and `pkg/content` as they are now. A floor is written G, B1 to B10 in Red Hook, and 1 to 3 from the top in the other buildings.

## 1. Order of work

Sorted by problems covered, weighted by how soon a player gets there. The eight problems of G count three times, each floor below B1 counts 15% less than the one above, and a problem in the other buildings counts 0.15. The weights are a guess, since there are no numbers on where players stop. With eight other sets of weights at least six of the first eight stayed among the first eight. Counting every floor below G the same would bring Vault Tortoise, Lamplighter, Cabinet Minister and Walking Choir into the first fifteen. The last two columns add up from the top and include the six.

|  | Design | Problems | In Red Hook | First met | Names | All covered | Red Hook covered | Size of the job |
|---|---|---|---|---|---|---|---|---|
| 1 | **Dye Wraith** | 50 | 30 | B1 | 11 | 16% | 21% | medium |
| 2 | **Stevedore** | 103 | 10 | G | 25 | 23% | 23% | small |
| 3 | **Book Moth** | 62 | 24 | G | 13 | 26% | 29% | small |
| 4 | **Mangle Toad** | 46 | 18 | G | 11 | 29% | 33% | small |
| 5 | **Grandfather** | 67 | 13 | B3 | 16 | 34% | 37% | medium |
| 6 | **Kiln Hermit** | 74 | 17 | B4 | 17 | 38% | 41% | medium |
| 7 | **Heap Mole** | 71 | 20 | B4 | 16 | 43% | 46% | small |
| 8 | **Old Turner** | 58 | 22 | B3 | 10 | 46% | 51% | medium |
| 9 | **Spinning Jenny** | 30 | 13 | G | 8 | 48% | 54% | small |
| 10 | **Runaway Wheel** | 55 | 11 | B1 | 12 | 51% | 57% | small |
| 11 | **Invisible Hand** | 80 | 14 | B9 | 19 | 56% | 60% | small |
| 12 | **Vitriol Diver** | 33 | 20 | B4 | 7 | 58% | 65% | medium |
| 13 | **Quill-Pig** | 60 | 9 | B5 | 15 | 62% | 67% | small |
| 14 | **Millstone Snail** | 41 | 10 | B1 | 10 | 65% | 70% | small |
| 15 | **Mill Fly** | 29 | 10 | B2 | 6 | 67% | 72% | medium |
| 16 | **Melancholy Elephant** | 41 | 15 | B4 | 8 | 69% | 76% | large |
| 17 | **Wandering Drain** | 32 | 10 | B4 | 7 | 71% | 78% | medium |
| 18 | **Cabinet Minister** | 45 | 13 | B5 | 9 | 74% | 82% | small |
| 19 | **Lamplighter** | 45 | 7 | B4 | 11 | 77% | 83% | small |
| 20 | **Shearjaw** | 34 | 17 | B5 | 6 | 79% | 88% | small |
| 21 | **Assayer** | 41 | 9 | B6 | 9 | 81% | 90% | small |
| 22 | **Walking Choir** | 44 | 16 | B10 | 7 | 84% | 94% | small to medium |
| 23 | **Vault Tortoise** | 49 |  | Ledger Vaults 1 | 12 | 87% | 94% | medium |
| 24 | **Tape Chameleon** | 39 | 5 | B7 | 8 | 90% | 95% | small |
| 25 | **Unfinished Angel** | 36 | 7 | B10 | 8 | 92% | 97% | large |
| 26 | **Steam Tup** | 36 |  | Big Ben 3 | 8 | 94% | 97% | small to medium |
| 27 | **Printer's Devil** | 20 | 9 | B7 | 4 | 95% | 99% | medium |
| 28 | **Switchboard Kraken** | 27 | 5 | B8 | 6 | 97% | 100% | large |
| 29 | **Cracked Bell** | 30 |  | Shutterglass 1 | 8 | 99% | 100% | small |
| 30 | **Titan Arum** | 19 |  | Kew 1 | 4 | 100% | 100% | medium |

Two shortcuts:

- **If thirty is too many**, leave out the last four. That costs 96 problems. Stand-ins: Printer's Devil: the printing press; Switchboard Kraken: the Tape Chameleon; Cracked Bell: the Grandfather; Titan Arum: the Lady of the Lilies.
- **Shared mechanics.** Jenny and the Runaway Wheel are one limb repeated six times and turn by a sixth, so their loops close by themselves. Snail, Hermit and Tortoise are all a shell on a simple body. Whoever builds one should build the next.

## 2. The thirty designs

Each is meant to differ from the others in posture first, then in face and weapon. No new design has teeth: only Shearjaw bites at all, with one clean blade. Each heading is the title used after "The". The first eight have rough poses in `bestiary/rough/` of the battle scratch folder.

### 1. Dye Wraith

A washerwoman made of the wet cloth itself, bent over her own copper. The hood is a fold with nothing in it but two small lights, the arms are twisted lengths of cloth, and the weapon is the dyer's stick.

- **Outline:** A round back and a long slanting stick over a tub. In the strike it becomes a wave with five wet ends.
- **Idle:** stirs one full circle; steam rises. **Hit:** slops back, water over the rim, the hood flares. **Strike:** sinks into the pan, rears up as a wave and breaks over the hero. **Fall:** the cloth loses its shape from the hood down and slides over the rim; the stick stays standing.
- **Work:** medium: folds must travel with the cloth.
- **Rough (`wraith.jpg`):** a at rest, b for the strike. Dropped: standing with a pole across the shoulders, which hid the figure behind its laundry.
- **Covers 50 problems, 11 names:** Dye Copper, Bleaching Cistern, Indigo Vats, Marbling Trough, Worm Tub, Soap Pan, Lily Pool, Paper Vat, Ink Vats, Vitriol Tub, Tar Trough.

### 2. Stevedore

The load walks. Two heavy bales are its jaws without teeth, and eyes blink in the gap between them. It has boots, two bale hooks for hands, and a jib over its head with a parcel for bait, like an angler fish.

- **Outline:** A wide block on short legs under a high arch, with something small dangling in front.
- **Idle:** shifts its weight, the bait swings, the eyes blink. **Hit:** the upper bale slides and is caught. **Strike:** the jib swings the bait into the hero. **Fall:** the hoops burst and the goods tumble; the boots stand a moment longer, with nobody in them.
- **Work:** small, and the cheapest to vary: only the load and the bait change.
- **Rough (`stevedore.jpg`):** b chosen, the most unlike a person. a is a good second for tall loads. c has too small a face.
- **Covers 103 problems, 25 names:** Baling Table, Bale Breaker, Turntable Crane, Sack Hoist, Stone Crane, Bale Crane, Cask Gantry, Loading Barrow, Tally Crates, Sack Truck, Pane Crates, Casting Ladle, Mail Van, Luggage Barrow, Travelling Crane, Cycad Trolley, Gold Trolley, Packing Table, Scissel Bundles, Ingot Moulds, Despatch Chute, Bundle Trolley, Crane Ladle, Anchor Blocks, Sheer Legs.

### 3. Book Moth

The covers are its wings, the sewn sections its body, two quill pens its feelers, a pair of spectacles its eyes, and the ribbon marker a rolled-up tongue. It has bookbinder's needles for legs.

- **Outline:** Two great square wings standing up behind a small head.
- **Idle:** the covers breathe, the tongue curls and uncurls. **Hit:** pages fly out, the covers half shut in front of it. **Strike:** lifts off and claps its covers on the hero, as one shuts a book on a fly. **Fall:** falls open on its back; the pages turn by themselves until the ribbon marks the place.
- **Work:** small.
- **Rough (`moth.jpg`):** a at rest, b for the strike. Dropped: upright in its covers as a cloak, which read as a box with a head.
- **Covers 62 problems, 13 names:** Inspection Table, Drying Rails, Sewing Frame, Folding Table, Swatch Books, Bookstall, Wool Bins, Grading Table, Herbarium, Ledger Racks, File Stand, Folder, Brass Rubbing.

### 4. Mangle Toad

Two cast frames are the cheeks, two sycamore rollers the lips, and the pressure screws on top stand up as eyes. No teeth at all. The weapon is the wet cloth it uses as a tongue.

- **Outline:** A low toad with two balls on stalks and a long tongue on the floor.
- **Idle:** the rollers turn and the tongue moves by one repeat of its pattern; the eyes roll. **Hit:** the eyes screw down into the frames. **Strike:** rears, the rollers part, the tongue laps the hero in and gives him back flat. **Fall:** the tongue runs in until it is all gone; what is left lies there, ironed.
- **Work:** small.
- **Rough (`mangle.jpg`):** a at rest, c for the strike. b, the leap, is only good as an in-between.
- **Covers 46 problems, 11 names:** Sizing Frame, Winch Vat, Mangle, Drawing Frame, Web Press, Flattening Table, Rolling Mill, Finishing Rolls, Rotary Press, Hollander Beater, Wire Drawbench.

### 5. Grandfather

A longcase clock who fences. The dial is his face: the two winding holes are the eyes and the hands are the moustache. Cabriole legs, a pediment for a hat, the pendulum for a heart, and the minute hand for a foil.

- **Outline:** Tall, narrow and upright, a peaked hat, one long thin blade. The only one that stands straight.
- **Idle:** one swing of the pendulum each way, the point of the foil circles, the moustache ticks. **Hit:** the hands whirl round and the door flaps. **Strike:** a full lunge, on the stroke. **Fall:** the hands drop to half past six, the weights run down, he sits, and the pendulum stops.
- **Work:** medium.
- **Rough (`clock.jpg`):** a at rest, b for the strike. Dropped: the pendulum as a flail, which covered the face; it is kept for the Great Pendulum.
- **Covers 67 problems, 16 names:** Turret Clock, Escapement Bench, Dial Bench, Motion Work, Going Train, Striking Train, Dial Trestle, Regulators, Gilding Trestles, Great Pendulum, Sidereal Clock, Ship's Compass, Needle Telegraph, Dial Telegraph, Galvanometers, Great Clock.

### 6. Kiln Hermit

A hermit crab that has moved into a furnace. The brick kiln is the shell, the fire door its mouth, the damper rods its eye stalks, and two pairs of smith's tongs its claws.

- **Outline:** Low and wide in front, a tall chimney at the back.
- **Idle:** the fire breathes, a smoke ring, the tongs click. **Hit:** pulls everything in and slams the door. **Strike:** a glowing bar in the tongs, thrust at the hero with a breath of sparks. **Fall:** the legs fold, the fire goes out, and it is an ordinary kiln again.
- **Work:** medium; a new shell is a small job.
- **Rough (`crab.jpg`):** a at rest, b for the Cupola. Dropped: reared, where the tongs hid the eyes.
- **Covers 74 problems, 17 names:** Gas Retorts, Retort Furnace, Lancashire Boiler, Pot Furnace, Annealing Lehr, Marver, Bell Furnace, Saddle Boiler, Governor's Fire, Rating Oven, Annealing Furnace, Pot Furnaces, Assay Muffle, Casting Box, Cupola, Puddling Furnace, Nailers' Hearth.

### 7. Heap Mole

Lives in whatever lies in a heap. The shovels are his hands, as on any mole. Spectacles, a hard hat with a candle, and a red nose.

- **Outline:** A cone of lumps with a long nose and one raised shovel.
- **Idle:** sniffs; a few lumps roll down and he puts them back. **Hit:** ducks, the heap slumps, the candle stays level. **Strike:** dives and comes up in front with a shovelful for the hero. **Fall:** sinks into the heap until only the hat lies on it; the candle goes out.
- **Work:** small; the heap is one color for every variant.
- **Rough (`mole.jpg`):** a at rest, b for the strike. c would need legs, and then it is just a mole in a skirt.
- **Covers 71 problems, 16 names:** Timbered Heading, Sulphur Heap, Coal Tub, Coal Wagon, Wheat Heap, Rag Pens, Batch Bins, Cullet Bins, Coal Tender, Spoil Skip, Potting Bench, Root Cellar, Petal Baskets, Ash Sieves, Core Bench, Shake-Out Pit.

### 8. Old Turner

A lathe that has grown into its craftsman. The flywheel is his belly, the trestle his legs, one foot on the treadle. His fists are headstock and tailstock with the work spinning between them, and the beard is shavings.

- **Outline:** Bent double over a horizontal baluster, a wheel below.
- **Idle:** the work and the wheel run by whole turns, the treadle goes twice, a shaving drops. **Hit:** the spectacles jump, a chisel flies. **Strike:** takes the work off the lathe and uses it as a club. **Fall:** the wheel rolls out from under him and he folds up, beard last.
- **Work:** medium.
- **Rough (`turner.jpg`):** a at rest, c for the strike, b for the Pole Lathe.
- **Covers 58 problems, 10 names:** Wheel Cutter, Treadle Lathe, Wheel Lathe, Pole Lathe, Lens Grinder, Turning Bench, Polishing Bench, Dividing Engine, Reducing Machine, Pattern Lathe.

### 9. Spinning Jenny

A turned spindle for a waist, the six-armed swift for a skirt, hanks of yarn for flounces. No face, only the polished whorl. Bobbins on threads are the weapon.

- **Outline:** A wide cone, a thin waist and two raised arms: the only elegant one.
- **Idle:** the skirt turns by one arm out of six, so the loop closes by itself. **Hit:** a wobble out of the pirouette, one hank slips. **Strike:** spins up until the bobbins stand out level and pass through the hero, then a curtsy. **Fall:** the thread runs off and she unwinds down to the bare spindle, which tips over.
- **Work:** small: one arm, six times.
- **Covers 30 problems, 8 names:** Warping Mill, Reeling Swift, Ring Frame, Roving Frame, Spiral Stair, Winding Bench, Stranding Machine, Porcelain Vase.

### 10. Runaway Wheel

A great hub with six legs for spokes, and a boot on each. It has no rim, and no idea how to stop. One oil cup on the hub is its eye.

- **Outline:** A star of six boots. Nothing else in the city is all legs.
- **Idle:** walks on the spot by one spoke out of six. **Hit:** is knocked back a whole turn. **Strike:** rolls in and kicks with every boot in order. **Fall:** wobbles like a dropped coin and ends flat on its back, boots up.
- **Work:** small: one leg, six times.
- **Covers 55 problems, 12 names:** Dash Wheel, Flywheel, Treadwheel, Spare Wheel, Winding Winch, Wheel Blanks, Wheelsets, Transit Circle, Tumbling Drum, Edge Marker, Cable Sheave, Wheel Pattern.

### 11. Invisible Hand

Wherever the picture shows a person's place and no machine. A top hat, a stiff collar, spectacles and a pair of white gloves behind a rostrum, and nobody in them. The weapon is a gavel.

- **Outline:** A tub on one foot with a hat floating over it and gloves at both sides, with air between.
- **Idle:** drums its fingers; the hat tips to think. **Hit:** the hat jumps and a glove catches it. **Strike:** going, going, gone: the gavel. **Fall:** the gloves straighten the tie and fold on the desk, and the hat settles on top.
- **Work:** small; the furniture is what varies.
- **Covers 80 problems, 19 names:** Booking Office, Waiting Bench, Sofa Trestles, Cashier's Cage, Trading Ring, Auction Block, Portrait Studio, Ticket Barrier, Ticket Gate, Cashiers' Grille, Cashier's Rostrum, Round Settee, Coin Cage, Coin Table, Computers' Table, Tellers' Table, Message Counter, Tracing Desk, Pulpit.

### 12. Vitriol Diver

The lead chamber on legs: a suit of soldered sheet lead with a round window for a face and green fumes moving behind it. Lead boots, a valve wheel on the chest. The weapon is the hose, and what comes out of it.

- **Outline:** Broad, round-headed and heavy, a hose in a loop.
- **Idle:** the fumes turn behind the glass, the gauge trembles. **Hit:** pats a leak shut. **Strike:** leans in and turns the valve: a cloud. **Fall:** goes down slowly as the gas leaves, and the empty suit folds up.
- **Work:** medium.
- **Covers 33 problems, 7 names:** Gas Valves, Gas Purifiers, Lead Chamber, Bluestone Tanks, Wardian Cases, Acid Flasks, Daniell Cells.

### 13. Quill-Pig

The old word for a porcupine. A writing slope on castors for a body, two inkwells for eyes, a penholder nose, and every quill a pen.

- **Outline:** A low hump covered in long spines.
- **Idle:** the quills ripple as if a line were being written. **Hit:** ink splashes, the quills stand up. **Strike:** turns round and backs into the hero, as porcupines do. **Fall:** rolls over, the pens drop out one by one, and a sheet of blotting paper comes down.
- **Work:** small: one quill, sixty times.
- **Covers 60 problems, 15 names:** Gold Tooling, Drawing Table, Keeper's Desk, Fitters' Bench, Cactus Rockery, Writing Table, Ledger Desk, Double Desk, Chart Table, Logarithm Desk, Editor's Desk, Duty Desk, Drawing Board, Lofting Board, Varnish Bench.

### 14. Millstone Snail

The granite runner is its shell, the cast pan its foot, the yoke its neck, and two oil cups on stalks its eyes. The weapon is weight.

- **Outline:** One big disc on a low flat body.
- **Idle:** the stone grinds round by one furrow. **Hit:** goes in, sparks at the edge. **Strike:** lets the stone roll over the hero and back. **Fall:** the foot slides out, and the stone stands alone for a moment before it tips.
- **Work:** small.
- **Covers 41 problems, 10 names:** Edge-Runner Mill, Paper Reel, Millstones, Glass Samples, Crown Disc, Reel Stand, Reel Stack, Reel Bogie, Sand Mill, Grindstone.

### 15. Mill Fly

The spinners call the lint in the air "fly", and this is what becomes of it. A body of cotton fluff, two wire-clothed cylinders for eyes, bolting silk for wings, and a hand card on each foreleg.

- **Outline:** Two huge eyes, small wings laid back, front legs together.
- **Idle:** rubs its forelegs, which is carding; the wings hum. **Hit:** bursts into fluff and gathers again. **Strike:** darts in and combs the hero. **Fall:** comes apart into fluff and settles as dust; the two eyes roll away.
- **Work:** medium: fluff is hard in ink.
- **Covers 29 problems, 6 names:** Scutcher, Carding Engine, Bolting Reel, Winnowing Fan, Jigging Sieves, Dusting Devil.

### 16. Melancholy Elephant

Dickens wrote that the piston of a steam engine works "like the head of an elephant in a state of melancholy madness". The beam is the head and trunk, the fluted engine columns are the legs, the flywheels the ears.

- **Outline:** Large, round and patient, spoked wheels for ears.
- **Idle:** the head goes up and down once, the ears turn by whole spokes. **Hit:** loses a beat, steam from the gland. **Strike:** the trunk comes down, a full stroke of the beam. **Fall:** the engine runs down; it kneels, front legs first, and the ears turn a little longer.
- **Work:** large.
- **Covers 41 problems, 8 names:** Drainage Pump, Beam Engine, Feed Pump, Pumping Engine, Circulating Pump, Beam Press, Mill Engine, Steam Engine.

### 17. Wandering Drain

A length of sewer that has come loose: a worm of brick rings whose round opening is the mouth. The lantern that hangs in it is the light in its throat, the sluice gate its eyelid.

- **Outline:** A thick arch with a big round hole looking at you.
- **Idle:** the lantern swings, a trickle runs, the rings shift. **Hit:** a ripple of bricks from end to end. **Strike:** lunges, and the gate slams a hand's breadth in front of the hero with a gush of water. **Fall:** the rings lie down one after another like dominoes, and the lantern goes out.
- **Work:** medium; a ring is made once.
- **Covers 32 problems, 7 names:** Penstock Gates, Storm Drain, Penstock, Water Gate, Tunnel Rings, Tunnel Shield, Fern Grotto.

### 18. Cabinet Minister

A cabinet whose drawers are pulled out by different lengths, so that from the side they make the profile of a stern man: brow, nose, lips, chin. Lion's feet. The nose is the weapon.

- **Outline:** A tall block whose left edge is a face.
- **Idle:** the drawers slide a finger's breadth, and he mutters. **Hit:** every drawer slams shut, and there is no expression left. **Strike:** the nose shoots out to its full length, cards flying. **Fall:** all drawers run out at once, and he falls on his face, as cabinets do.
- **Work:** small.
- **Covers 45 problems, 9 names:** Card Index, Wardrobe, Seed Drawers, Apothecary, Labelled Drawers, Gold Racks, Chronometers, Chart Library, Crucible Shelf.

### 19. Lamplighter

A lantern for a head with the flame for a face, a pair of steps for legs, and the lighting pole for a lance.

- **Outline:** The tallest and thinnest: a steep A with a lamp on top.
- **Idle:** the flame leans, the steps shift their feet. **Hit:** the flame ducks to a blue bead. **Strike:** the pole comes down and touches the hero alight. **Fall:** the steps slide apart into the splits, and two fingers of smoke.
- **Work:** small.
- **Covers 45 problems, 11 names:** Lamp Store, Signal Levers, Board Steps, Magic Lantern, Gas Battery, Lever Frame, Platform Lamp, Spectroscope, Arc Lamp, Finished Castings, Mosaic Scaffold.

### 20. Shearjaw

The table is the lower jaw, the long curved knife the upper, hinged behind, and the counterweight is the tail. One clean blade and not a single tooth.

- **Outline:** Very long and low, a crocodile's line.
- **Idle:** the knife lifts and settles, the counterweight nods. **Hit:** the jaw claps shut on nothing. **Strike:** one snap. **Fall:** the legs slide apart and the knife comes down for the last time.
- **Work:** small.
- **Covers 34 problems, 6 names:** Board Shears, Guillotine, Bandsaw, Rag Cutters, Grafting Bench, Plate Shaver.

### 21. Assayer

A pillar, a beam for shoulders, two pans on chains for hands, and a pointer where the face would be. It does not hate the hero. It is finding out what he weighs.

- **Outline:** A letter T with two hanging bowls.
- **Idle:** the beam sways once and comes to rest. **Hit:** the pointer swings from stop to stop. **Strike:** drops a weight into one pan, and the other comes up under the hero's chin. **Fall:** the beam slips off its edge, the pans settle one inside the other, and the pillar bows.
- **Work:** small.
- **Covers 41 problems, 9 names:** Assay Balance, Parcel Scales, Sack Scales, Weighbridge, Clock Weights, Ingot Scales, Bullion Balance, Bag Scales, Coin Balances.

### 22. Walking Choir

Organ pipes really do have mouths and lips. Seven of them, tall to small, walk together in one carved case, all singing. The bellows underneath are lungs and feet. The weapon is a chord.

- **Outline:** A row of steps, like a town of towers.
- **Idle:** each mouth opens in its turn, the row breathes. **Hit:** one pipe comes in wrong and the others look at it. **Strike:** all of them at once, full organ. **Fall:** the air goes out, the pipes lean on each other, and one last low note.
- **Work:** small to medium.
- **Covers 44 problems, 7 names:** Organ Pipes, Organ Frame, Despatch Tubes, Pneumatic Tubes, Great Organ, Organ Bellows, Choir Stalls.

### 23. Vault Tortoise

Safe as a tortoise. The shell is riveted plate, the face a round vault door with its bolts all round, and the hinges are the neck.

- **Outline:** A dome with a round shield in front, on four short feet.
- **Idle:** the bolts slide in and out one after another. **Hit:** the door shuts, all bolts at once. **Strike:** the door swings open into the hero. **Fall:** the lock gives up; the door falls open and coins run out.
- **Work:** medium.
- **Covers 49 problems, 12 names:** Bullion Chest, Strong Room, Vault Door, Strongboxes, Safe Bench, Treasure Trolley, Ingot Room, Plate Truck, Moulding Flask, Tesserae Trays, Treasury Gates, Plate Chest.

### 24. Tape Chameleon

The glass dome of the stock ticker is its turning eye, the paper tape its tongue, the spare reel its curled tail. It climbs on three small wheels.

- **Outline:** A curled tail at one end, a domed eye at the other, a long straight tongue.
- **Idle:** the eye turns on its own, the tail winds by one printed word. **Hit:** the dome fogs. **Strike:** the tongue shoots out, sticks, and comes back with a price on it. **Fall:** all the tape runs out in a heap, and the last thing on it is a full stop.
- **Work:** small.
- **Covers 39 problems, 8 names:** Linotype, Stock Tickers, Stock Ticker, Seismograph, Inspection Band, Typewriters, Morse Inker, Hughes Printer.

### 25. Unfinished Angel

Carved to the waist, still a square block below. One wing is gilded, the other only roughed out, and the face is not yet cut. She holds mallet and chisel and works on herself.

- **Outline:** Upright, one feathered wing and one slab.
- **Idle:** one tap at her own side, a chip falls. **Hit:** chips fly, and there is a little more of her face. **Strike:** the finished wing comes round like a door. **Fall:** she kneels, folds the wing over herself and is a figure on a block again.
- **Work:** large.
- **Covers 36 problems, 8 names:** Lime-Wood Angel, Column Trestles, Marble Star, Eagle Lectern, Nelson's Tomb, Wellington's Tomb, Carved Capital, Knight's Effigy.

### 26. Steam Tup

The falling block of a steam hammer is called the tup, and so is a ram. The block is his head, the piston his neck, two curled steam pipes the horns, and the bowed iron frame his legs.

- **Outline:** A ram's horns between two bent pillars.
- **Idle:** lowers his head onto an egg in a wine glass and stops in time, the trick Nasmyth showed visitors. **Hit:** steam from both horns. **Strike:** one blow, straight, from full height. **Fall:** the piston sinks, the head comes to rest on the anvil, and the egg cracks.
- **Work:** small to medium.
- **Covers 36 problems, 8 names:** Clapper Forge, Steam Hammer, Lever Press, Blank Cutter, Die Bench, Dynamo, Porter Bar, Smith's Anvil.

### 27. Printer's Devil

What every print shop called its boy. A small ink-black imp whose wings are the upper and the lower case, compartments and all. His tail ends in the printer's pointing hand, and he throws type from a composing stick.

- **Outline:** Small, crouching, bat wings with a grid.
- **Idle:** juggles three letters. **Hit:** drops a letter and puts his foot on it. **Strike:** flicks a line of type, which arrives as a word. **Fall:** is pied: he and his cases go down in a heap of letters.
- **Work:** medium.
- **Covers 20 problems, 4 names:** Type Case, Imposing Stone, Type Cases, Engraver's Block.

### 28. Switchboard Kraken

The board is the head, its rows of little falling shutters are the eyelids, and every cord is an arm with a brass plug at the end.

- **Outline:** A square head over a tangle of curves.
- **Idle:** the arms change places, two shutters blink. **Hit:** half the shutters drop. **Strike:** plugs the hero in. **Fall:** the cords go limp and every shutter falls.
- **Work:** large: many curves that must not tangle.
- **Covers 27 problems, 6 names:** Valve Board, Switchboard, Switch Panel, Cable Tank, Test Bench, Chain Forge.

### 29. Cracked Bell

The bell is a cloak with a crown on top, the crack a sly mouth, and the clapper its single foot. It hops.

- **Outline:** A bell. Children could draw it, and it reads at any size.
- **Idle:** leans, and hums. **Hit:** rings, and is the only one annoyed by it. **Strike:** tips back, and the clapper swings out from under the hem. **Fall:** sits down on its own foot and is silent.
- **Work:** small.
- **Covers 30 problems, 8 names:** Crier's Rostrum, Hour Bell, Quarter Bells, Tuning Mill, Loam Mould, Raw Bell, Cloche Frame, Buoy Store.

### 30. Titan Arum

The flower that smells of old meat. The pleated leaf is a ruff, the long spike a nose and a club, the pot its shoes, and the roots that broke out of the pot its legs.

- **Outline:** A frilled collar with one tall spike on a small pot.
- **Idle:** the ruff opens a little, and nobody wants to breathe in. **Hit:** shuts like an umbrella. **Strike:** bows, and the spike comes down in a cloud of pollen. **Fall:** wilts over the edge of the pot, slowly and with some theatre.
- **Work:** medium.
- **Covers 19 problems, 4 names:** Banana Grove, Great Palm, Orchid Stand, Titan Arum.

## 3. Variants

The plan uses 176 variants: 56 change only color or pattern (c), 120 exchange a part (p). The same variant often serves several machines. All keep the clips of their body. Until a variant exists, the row of its machine in `foes.tsv` should name the plain body, otherwise the app falls back to one of the nine old enemies.

**These 62 came first, and all are drawn.** Without them a floor would show the same picture on two machines:

- G: Jacquard Loom *carpet*, Jacquard Loom *iron*, Jacquard Loom *dobby*
- B1: Dye Wraith *white*, Dye Wraith *indigo*, Mangle Toad *winch*
- B2: Mill Fly *fan*, Spinning Jenny *rove*, Spinning Jenny *ring*
- B3: Old Turner *plate*, Grandfather *enamel*, Grandfather *flatbed*
- B4: Wandering Drain *gate*, Vitriol Diver *lime*
- B5: Book Moth *sewn*, Book Moth *sheet*
- B6: Vitriol Diver *bluestone*, Dye Wraith *worm*
- B7: Printer's Devil *forme*
- B8: Melancholy Elephant *feed*
- B9: Invisible Hand *counter*
- B10: Walking Choir *bellows*
- Sorting Mills 1: Stevedore *crane*
- Sorting Mills 2: Book Moth *cloth*
- Sorting Mills 3: Stevedore *crates*, Stevedore *sacks*, Runaway Wheel *wood*
- Shutterglass 1: Invisible Hand *crowd*, Invisible Hand *grille*
- Shutterglass 2: lighthouse lens *camera*, lighthouse lens *tube*
- Shutterglass 3: Heap Mole *sand*, Kiln Hermit *cone*
- Big Ben 1: Cracked Bell *quarters*
- Big Ben 2: Grandfather *dial*
- Big Ben 3: Assayer *gold*, Cracked Bell *raw*
- Railworks 1: tank engine *coach*
- Railworks 2: Old Turner *wheel*
- Railworks 3: Wandering Drain *rings*
- Kew 1: Titan Arum *banana*, Titan Arum *palm*
- Kew 3: Heap Mole *earth*, pot still *glass*
- Ledger Vaults 1: Invisible Hand *bench*
- Ledger Vaults 2: Quill-Pig *double*
- Ledger Vaults 3: Vault Tortoise *chest*, Vault Tortoise *gold*, Vault Tortoise *safe*
- Greenwich 2: lighthouse lens *globe*
- Greenwich 3: Difference Engine *tide*
- Mint 2: Mangle Toad *steel*, Steam Tup *anvil*
- Mint 3: Kiln Hermit *bench*
- Fleet Street 1: Tape Chameleon *slug*, Printer's Devil *graver*
- Telegraph 1: Tape Chameleon *keys*
- Telegraph 3: Switchboard Kraken *cable*
- Foundry 1: Quill-Pig *compass*
- Citadel 1: Walking Choir *gilt*, Unfinished Angel *marble*
- Citadel 3: Unfinished Angel *effigy*

What each one changes. Those of the list above are in bold.

| Design | Variants |
|---|---|
| Dye Wraith | **white** (c): bleached cloth or paper pulp<br>**indigo** (c): blue cloth with a green hem<br>marbled (c): combed pattern<br>soap (c): yellow-grey, froth on the rim<br>black (c): ink, or tar in a brown tub<br>vitriol (c): blue liquor<br>**worm** (p): a copper coil rears out of the tub, no cloth<br>lily (p): stone basin, lily pads, one flower |
| Stevedore | bales (p): hooped bales marked RH<br>burst (p): a bale split open, cotton in the gap<br>**sacks** (p): sacks and mailbags<br>**crates** (p): crates with stencils<br>**crane** (p): small load, long iron jib, stone or crate on the hook<br>ladle (p): a glowing ladle on the hook<br>casks (p): two casks<br>trunks (p): trunks and hat boxes<br>plant (p): a tub plant<br>gold (p): ingots<br>scissel (p): bundles of strip full of holes<br>papers (p): bundles of the Gazette<br>anchor (p): an anchor on the hook |
| Book Moth | **cloth** (c): woven wings with holes in them<br>**sheet** (c): no covers, printed sheets<br>swatch (c): wings of cuttings<br>news (c): headlines<br>ledger (c): red leather, ruled pages<br>pressed (c): dried flowers with labels<br>rubbing (c): knights in black wax<br>**sewn** (p): bare sections and loose cords<br>fleece (c): wings of felt |
| Mangle Toad | copper (c): copper drying cylinders, white warp<br>**winch** (p): slatted winch, green rope<br>cans (p): four small pairs of rollers, sliver cans<br>web (c): red and steel cylinders, printed paper<br>glass (c): a sheet of glass for a tongue<br>**steel** (c): iron rolls, red-hot bar<br>cold (c): iron rolls, bright strip |
| Grandfather | **flatbed** (p): open movement on a bed for a chest<br>bones (p): no case, only anchor, wheels and pendulum<br>**enamel** (c): white dial, numerals only as far as IIII<br>**dial** (p): the opal dial and the giant gilded hands<br>needles (p): a small gothic case, two needles<br>compass (p): binnacle, compass card, two iron balls |
| Kiln Hermit | **bench** (p): a shell with six round mouths<br>flasks (p): four colored glass retorts on top<br>boiler (p): a boiler lying across the back, two fires<br>**cone** (p): the glasshouse cone, a blowpipe in the tongs<br>marble (p): a chimneypiece with a clock<br>cupola (p): a tall riveted stack |
| Heap Mole | coal (c): black<br>sulphur (c): yellow<br>clay (p): brown, a pit prop and lintel over him<br>wheat (c): gold<br>rags (c): five colors<br>**sand** (c): pale<br>cullet (c): green, sharp<br>**earth** (c): brown with roots, trowels for shovels<br>petals (c): pink<br>ash (c): grey<br>wagon (p): the heap rides in a wagon |
| Old Turner | **plate** (p): the dividing plate for a belly<br>**wheel** (p): a red driving wheel between the fists<br>pole (p): the ash pole over his head<br>lens (p): a disc of glass or a buffing wheel between the fists |
| Spinning Jenny | warp (p): a tall reel of colored warp for a skirt<br>**ring** (c): colored tubes round the hem<br>**rove** (p): flyers for arms, fat bobbins<br>copper (c): copper wire for yarn<br>stair (p): treads and a handrail for a skirt<br>china (c): blue and white porcelain |
| Runaway Wheel | drum (p): a closed drum, the boots come out of its portholes<br>treads (p): timber rim with treads<br>**wood** (c): wood, cogs between the boots<br>brass (c): brass, milled edge<br>iron (p): two wheels on an axle<br>circle (c): a divided brass circle |
| Invisible Hand | **counter** (p): a counter, rubber stamp for the gavel<br>**grille** (p): behind brass bars<br>**bench** (p): sits, legs crossed, with a newspaper<br>sofa (p): lies on a red buttoned sofa<br>**crowd** (p): two or three of them at once |
| Vitriol Diver | gas (c): blue gas, gauge at the belt<br>**lime** (c): white gas, lime on the boots<br>**bluestone** (p): blue crystals on the shoulders<br>ferns (p): glass case for a helmet, ferns inside<br>flasks (p): a round flask for a helmet |
| Quill-Pig | **compass** (p): dividers, set squares and a T-square among the pens<br>tools (p): tools with wooden handles for pens<br>**double** (p): two back to back<br>cactus (p): a green barrel cactus in a pot<br>brushes (p): wet brushes for pens |
| Millstone Snail | paper (c): a reel of paper; the web is the foot<br>furrows (c): pale stone with dressed furrows<br>glass (c): a disc of crown glass |
| Mill Fly | **fan** (p): round fan housings for eyes<br>silk (p): six-sided silk reels for eyes<br>rags (c): grey shoddy |
| Melancholy Elephant | pump (p): two brass barrels for forelegs, a hose for the trunk<br>**feed** (p): a calf: one cylinder, one wheel<br>press (p): a coining die under the forefoot |
| Wandering Drain | **gate** (p): the gate half down<br>**rings** (c): bolted iron rings<br>shield (p): a face of iron cells<br>grotto (p): mossy rock and ferns |
| Cabinet Minister | wardrobe (p): one door and coat sleeves<br>seeds (c): small drawers, a sprout<br>gold (p): open shelves with ingots or pots<br>watches (c): a watch in every drawer<br>charts (p): rolled charts for drawers |
| Lamplighter | signal (p): a semaphore arm for the pole<br>steps (p): longer steps, a price card or a trowel in hand<br>lantern (p): projector head that throws a picture<br>jets (p): a comb of gas flames<br>arc (p): two carbons and a white star<br>iron (c): cast-iron post for legs |
| Shearjaw | saw (p): the blade is a band round two wheels<br>wheel (p): a straight knife and a red handwheel<br>rags (c): rags hanging from the jaw |
| Assayer | parcel (p): one platform and a dial<br>sacks (p): sacks or iron weights in the pans<br>**gold** (c): gold and coin bags in the pans |
| Walking Choir | **gilt** (c): gilded, with angels on the case<br>**bellows** (p): bare frame, three pipes, open bellows<br>tubes (p): brass trumpet mouths |
| Vault Tortoise | **chest** (p): oak, iron bands and a padlock<br>**safe** (p): a square green safe<br>**gold** (c): ingots for scutes<br>plates (p): curved printing plates<br>flask (p): ribbed moulding box<br>mosaic (c): gold and blue tesserae |
| Tape Chameleon | **slug** (p): the linotype's magazine for a crest, a hot slug for the tongue<br>**keys** (p): piano or type keys along the back<br>trace (c): a trembling line on the tape<br>coins (c): a band of sovereigns for the tongue |
| Unfinished Angel | **marble** (c): white marble, both hands on a staff<br>**effigy** (p): plate armour, shield for a wing<br>column (p): a turned post or acanthus up to the waist<br>eagle (p): an eagle's head, all brass, a book |
| Steam Tup | **anvil** (p): the anvil's horn, a smith's block for a body<br>lever (p): a flywheel at the shoulder<br>coils (p): horns wound with copper |
| Printer's Devil | **forme** (p): crouches on a locked page and holds it as a shield<br>**graver** (c): gravers for a stick, a wood block |
| Switchboard Kraken | steam (p): hoses and valve wheels<br>marble (p): a marble board with knife switches<br>**cable** (p): rises from a tank, coil on coil<br>chain (p): iron links and shackles |
| Cracked Bell | **quarters** (p): four small ones<br>handbell (p): a wooden handle for a crown<br>upturned (p): mouth up in a frame<br>loam (c): clay, on brick feet<br>**raw** (c): dark, sand still on it<br>glass (p): a glass cloche with a seedling<br>buoy (p): a red cone with a cage |
| Titan Arum | **palm** (p): a crown of fronds<br>**banana** (p): torn leaves, a bunch for a club<br>orchid (p): three small heads |
| Jacquard Loom | **carpet** (p): a creel of bobbins, a thick tongue<br>**iron** (p): green cast iron, belts and pulley<br>**dobby** (p): a lattice of pegs for cards<br>cards (p): a keyboard for the lower jaw |
| Difference Engine | **tide** (p): pulleys and a cord for the figure wheels |
| pot still | **glass** (p): glass bulb and funnel |
| printing press | bundle (p): a handwheel for the eagle, goods in the chest<br>standing (p): two columns and a big screw<br>veneer (p): a row of screws, a round table for a shield<br>copy (p): a bar with brass balls |
| tank engine | redlead (p): boiler in red lead on cradles, no wheels<br>express (p): green, one pair of tall wheels<br>**coach** (p): a carriage, doors that fly open |
| lighthouse lens | **camera** (p): bellows and a black cloth<br>**tube** (p): a telescope that slides out<br>**globe** (p): a globe in its ring<br>theodolite (p): a theodolite<br>scope (p): a microscope<br>orrery (p): the sun with planets on arms |

### Is it still dull?

The nine old enemies gave a whole floor three creatures at most. With all variants the longest stretch with one and the same picture is 8 problems (B10). The same body in different variants runs longer than eight problems on these floors:

- B2: Spinning Jenny, 12 problems
- B4: Wandering Drain, 10 problems
- B7: Printer's Devil, 9 problems
- B10: Walking Choir, 16 problems
- Sorting Mills 1: Mill Fly, 9 problems
- Sorting Mills 3: Wandering Drain, 10 problems
- Shutterglass 2: lighthouse lens, 16 problems
- Railworks 3: tank engine, 10 problems
- Kew 1: Titan Arum, 10 problems
- Greenwich 1: lighthouse lens, 9 problems
- Mint 2: Mangle Toad, 9 problems
- Citadel 1: Walking Choir, 10 problems
- Citadel 3: Unfinished Angel, 10 problems

A machine with eight problems, as in B10, still shows one enemy eight times. If that is felt, the cheapest cure is in the app: let every second problem of a machine use the plain body instead of its variant.

## 4. Bosses

17 designs have a form of their own, and all of them are made. The rule: the last room shows the boss of the grandest machine on that floor, the one the picture is built around. It goes into `boss_file` and `boss_title` of the eighth machine's row, which the app already reads. No machine is last on two floors, so no two bosses compete for a row.

| Boss of | Title | What is different | Floors |
|---|---|---|---|
| Jacquard Loom | **Pattern Queen** | made (`weaver`): the Jacquard with its whole pattern | G, Citadel 2 |
| Difference Engine | **Hydra of Columns** | made (`hydra`): every column of the engine a neck | B3, Ledger Vaults 2, Greenwich 3 |
| Dye Wraith | **Washers at the Ford** | three washerwomen round one copper, wringing one cloth; in the old stories they wash for whoever is about to die | B1 |
| Spinning Jenny | **Prima** | the skirt in three tiers with ninety spindles, as many as on the great mule behind that floor | B2 |
| Wandering Drain | **Junction** | three tunnels grown together, three lanterns, one voice | B4, Sorting Mills 3, Railworks 3 |
| Cabinet Minister | **Prime Minister** | twice as wide, a profile on both sides, and they disagree | B5, Kew 2 |
| Assayer | **Last Assay** | stands in its glass case with the doors for wings; the pans are large enough to stand in | B6, Sorting Mills 1, Ledger Vaults 1, Mint 1 |
| printing press | **Columbian** | reared up, the eagle's wings spread wide, both ink balls high | B7, Sorting Mills 2, Fleet Street 1 |
| Melancholy Elephant | **Engine House** | both flywheels for ears and the brick engine house on its back | B8, Kew 3, Fleet Street 3, Telegraph 2 |
| tank engine | **Night Express** | two engines coupled, one fire | B9, Railworks 1 |
| Walking Choir | **Great Organ** | four rows of pipes, gilded, all stops out | B10, Citadel 1 |
| lighthouse lens | **First Order Light** | lit; the beam goes round, and it stands on six legs | Shutterglass 2, Greenwich 1 |
| Grandfather | **Great-Grandfather** | the tower clock: opal dial, the two giant hands as sword and dagger, a bell under the hat | Big Ben 2, Greenwich 2 |
| Kiln Hermit | **Great Cone** | the whole glasshouse cone or cupola, six pairs of tongs | Shutterglass 3, Big Ben 3, Mint 3, Foundry 2 |
| Vault Tortoise | **Old Lady of the Vault** | the great round door as a face and all the gold behind it | Ledger Vaults 3 |
| Switchboard Kraken | **Atlantic Cable** | no board any more, only cable | Telegraph 1, Telegraph 3 |
| Unfinished Angel | **Finished Angel** | the same angel, carved to the end: two gilded wings and a face at last | Citadel 3 |

The other 8 floors have a grand machine whose body needs no extra form. It only stands there larger, as the app already does.

| Floor | Last machine | Grandest machine | Who holds the last room |
|---|---|---|---|
| G | Dobby Loom | Jacquard Loom | Jacquard Loom, boss form |
| B1 | Mangle | Dye Copper | Dye Wraith, boss form |
| B2 | Roving Frame | the mule on the stage | Spinning Jenny, boss form |
| B3 | Dial Bench | Difference Engine | Difference Engine, boss form |
| B4 | Gas Purifiers | the junction of the sewers | Wandering Drain, boss form |
| B5 | Swatch Books | Card Index | Cabinet Minister, boss form |
| B6 | Assay Balance | Assay Balance itself | Assayer, boss form |
| B7 | Guillotine | Hand Press | printing press, boss form |
| B8 | Wheel Lathe | Beam Engine | Melancholy Elephant, boss form |
| B9 | Parcel Scales | Tank Engine | tank engine, boss form |
| B10 | Sofa Trestles | Organ Pipes | Walking Choir, boss form |
| Sorting Mills 1 | Sack Scales | Sack Scales itself | Assayer, boss form |
| Sorting Mills 2 | Weighbridge | Baling Press | printing press, boss form |
| Sorting Mills 3 | Sack Truck | Penstock | Wandering Drain, boss form |
| Shutterglass 1 | Glass Samples | Trading Ring | Invisible Hand, larger |
| Shutterglass 2 | Magic Lantern | Lighthouse Lens | lighthouse lens, boss form |
| Shutterglass 3 | Pane Crates | Pot Furnace | Kiln Hermit, boss form |
| Big Ben 1 | Striking Train | Hour Bell | Cracked Bell, larger |
| Big Ben 2 | Turret Clock | Dial Trestle | Grandfather, boss form |
| Big Ben 3 | Clapper Forge | Bell Furnace | Kiln Hermit, boss form |
| Railworks 1 | Lever Frame | Express Engine | tank engine, boss form |
| Railworks 2 | Wheelsets | Steam Hammer | Steam Tup, larger |
| Railworks 3 | Pumping Engine | Tunnel Shield | Wandering Drain, boss form |
| Kew 1 | Cactus Rockery | Great Palm | Titan Arum *palm*, larger |
| Kew 2 | Potting Bench | Seed Drawers | Cabinet Minister, boss form |
| Kew 3 | Circulating Pump | Circulating Pump itself | Melancholy Elephant, boss form |
| Ledger Vaults 1 | Bullion Chest | Bullion Balance | Assayer, boss form |
| Ledger Vaults 2 | Copying Press | Difference Engine | Difference Engine, boss form |
| Ledger Vaults 3 | Safe Bench | Vault Door | Vault Tortoise, boss form |
| Greenwich 1 | Chart Table | Great Refractor | lighthouse lens, boss form |
| Greenwich 2 | Treadle Lathe | Ship's Compass | Grandfather, boss form |
| Greenwich 3 | Computers' Table | Difference Engine | Difference Engine, boss form |
| Mint 1 | Coin Balances | Coin Balances itself | Assayer, boss form |
| Mint 2 | Edge Marker | Rolling Mill | Mangle Toad *steel*, larger |
| Mint 3 | Assay Muffle | Assay Muffle itself | Kiln Hermit, boss form |
| Fleet Street 1 | Imposing Stone | Galley Press | printing press, boss form |
| Fleet Street 2 | Bundle Trolley | Rotary Press | Mangle Toad *web*, larger |
| Fleet Street 3 | Hollander Beater | Mill Engine | Melancholy Elephant, boss form |
| Telegraph 1 | Message Counter | Switchboard | Switchboard Kraken, boss form |
| Telegraph 2 | Vitriol Tub | Steam Engine | Melancholy Elephant, boss form |
| Telegraph 3 | Buoy Store | Cable Tank | Switchboard Kraken, boss form |
| Foundry 1 | Varnish Bench | Wheel Pattern | Runaway Wheel *wood*, larger |
| Foundry 2 | Grindstone | Cupola | Kiln Hermit, boss form |
| Foundry 3 | Chain Forge | Steam Hammer | Steam Tup, larger |
| Citadel 1 | Eagle Lectern | Great Organ | Walking Choir, boss form |
| Citadel 2 | Copper Still | Power Loom | Jacquard Loom, boss form |
| Citadel 3 | Plate Chest | Lime-Wood Angel, seen last in B10 | Unfinished Angel, boss form |

The last one is meant as an ending. The angel is met unfinished in B10, and at the bottom of the Citadel she is done.

If only a few can be made, take the Red Hook ones from the top, because that is where players start.

## 5. Every machine

In the order of the floors. Names that stand on several floors are listed once, at the first. Good: the machine's own parts are the body. Fair: a main part is missing. Loose: only the material or the mood is right. The variant "-" is the plain body. The title is empty where the foes track still has to name its creature.

| Machine | Floor | Problems | Design | Variant | Fit | Title | Note |
|---|---|---|---|---|---|---|---|
| Warping Mill | G | 1 | Spinning Jenny | warp | good | Warping Jenny | the great upright reel is her skirt, wound with colored warp |
| Sizing Frame | G | 1 | Mangle Toad | copper | good | Sizing Toad | the hot copper drying cylinders are the lips |
| Jacquard Loom | G | 1 | Jacquard Loom | - | good |  |  |
| Carpet Loom | G | 1 | Jacquard Loom | carpet | good | Carpet Loom | creel of bobbins for the card chain, a thick patterned tongue |
| Baling Table | G | 1 | Stevedore | bales | good | Bale Stevedore | the RH bales are his load |
| Inspection Table | G | 1 | Book Moth | cloth | good | Clothes Moth | the menders look for holes, and here is who makes them |
| Power Loom | G, Citadel 2 | 6 | Jacquard Loom | iron | good | Power Loom | green cast iron, belts, two shuttles |
| Dobby Loom | G | 1 | Jacquard Loom | dobby | good | Dobby Loom | checked cloth, a lattice of pegs for the cards |
| Edge-Runner Mill | B1 | 5 | Millstone Snail | - | good | Millstone Snail | the granite runner is the shell, madder in the pan |
| Dash Wheel | B1 | 5 | Runaway Wheel | drum | good | Dash Wheel | a closed drum: the boots kick out of its four portholes |
| Dye Copper | B1 | 5 | Dye Wraith | - | good | Dye Wraith | turkey red, out of the brick-set copper |
| Drying Rails | B1 | 4 | Book Moth | cloth | fair | Clothes Moth | lives on the hung cloth; the rails themselves are not in it |
| Bleaching Cistern | B1 | 4 | Dye Wraith | white | good | Bleach Wraith | a proper white ghost, smelling of chloride of lime |
| Indigo Vats | B1 | 4 | Dye Wraith | indigo | good | Indigo Wraith | hem green, shoulders blue, as the cloth turns in the air |
| Winch Vat | B1 | 4 | Mangle Toad | winch | fair | Winch Toad | the slatted winch and its endless green rope for lips and tongue |
| Mangle | B1 | 4 | Mangle Toad | - | good | Mangle Toad |  |
| Bale Breaker | B2 | 5 | Stevedore | burst | good | Burst Bale | a torn bale, cotton coming out at every seam |
| Scutcher | B2 | 5 | Mill Fly | fan | good | Scutcher Fly | the eyes are the two fan housings |
| Carding Engine | B2 | 5 | Mill Fly | - | good | Mill Fly | the wire-clothed cylinders are its eyes, and it cards with its forelegs |
| Drawing Frame | B2 | 4 | Mangle Toad | cans | fair | Drawing Toad | rollers, slivers and cans, but four small pairs and not one great one |
| Bundling Press | B2 | 4 | printing press | bundle | good | Bundling Press | handwheel for the eagle, a blue-papered bundle in the chest |
| Reeling Swift | B2 | 4 | Spinning Jenny | - | good | Spinning Jenny |  |
| Ring Frame | B2 | 4 | Spinning Jenny | ring | good | Ring Jenny | colored tubes of finished yarn round the hem |
| Roving Frame | B2 | 4 | Spinning Jenny | rove | good | Roving Jenny | flyers for arms, fat white bobbins |
| Wheel Cutter | B3, Big Ben 2 | 9 | Old Turner | plate | good | Wheel Cutter | the dividing plate is his belly |
| Turret Clock | B3, Big Ben 2 | 8 | Grandfather | flatbed | good | Turret Grandfather | open flat-bed movement for a chest |
| Difference Engine | B3, Ledger Vaults 2, Greenwich 3 | 13 | Difference Engine | - | good | Carry Serpent |  |
| Card Cutter | B3 | 5 | Jacquard Loom | cards | fair | Card Cutter | it makes the chain of cards the loom stings with; the piano keys are only the lower jaw |
| Treadle Lathe | B3, Greenwich 2 | 9 | Old Turner | - | good | Old Turner |  |
| Engraving Bench | B3 | 4 | lighthouse lens | theodolite | good | Theodolite | theodolite and sextant stand on that bench, lit through a water globe |
| Escapement Bench | B3 | 4 | Grandfather | bones | good | Bare Escapement | no case: the anchor rocks where the shoulders are |
| Dial Bench | B3 | 4 | Grandfather | enamel | good | Unpainted Face | a white dial that has only got as far as IIII |
| Timbered Heading | B4 | 5 | Heap Mole | clay | good | Clay Mole | the miners' job, done by the one who does it best |
| Penstock Gates | B4 | 5 | Wandering Drain | gate | good | Penstock | the gate is half down, like a heavy eyelid |
| Storm Drain | B4 | 5 | Wandering Drain | - | good | Wandering Drain |  |
| Gas Retorts | B4 | 5 | Kiln Hermit | bench | good | Retort Hermit | six round mouths in the shell |
| Lamp Store | B4 | 4 | Lamplighter | - | good | Lamplighter |  |
| Drainage Pump | B4 | 4 | Melancholy Elephant | pump | good | Pumping Elephant | the small hand pump: two brass barrels for forelegs, the hose for a trunk |
| Gas Valves | B4 | 4 | Vitriol Diver | gas | good | Gas Diver | valve wheel on the chest, pressure gauge at the belt |
| Gas Purifiers | B4 | 4 | Vitriol Diver | lime | fair | Lime Diver | sealed and full of gas, but the machine is a row of flat boxes |
| Sewing Frame | B5 | 6 | Book Moth | sewn | good | Sewn Moth | no covers yet: bare sections, five cords, loose thread |
| Standing Press | B5 | 5 | printing press | standing | good | Standing Press | two columns and the great screw, a handwheel for a head |
| Board Shears | B5 | 5 | Shearjaw | - | good | Shearjaw |  |
| Card Index | B5 | 5 | Cabinet Minister | - | good | Cabinet Minister |  |
| Folding Table | B5, Fleet Street 2 | 9 | Book Moth | sheet | good | Folded Moth | one printed sheet, folded and up in the air |
| Marbling Trough | B5 | 5 | Dye Wraith | marbled | good | Marbled Wraith | rises out of the trough with the combed colors on it |
| Gold Tooling | B5 | 5 | Quill-Pig | tools | good | Gilder's Quill-Pig | wooden handles and hot brass tools for quills |
| Swatch Books | B5 | 5 | Book Moth | swatch | good | Pattern Moth | the wings are a pattern book, forty cuttings each |
| Lead Chamber | B6 | 6 | Vitriol Diver | - | good | Vitriol Diver | the acid room's lead sheets and round window, on legs |
| Pot Still | B6 | 6 | pot still | - | good | Vitriol Swan |  |
| Worm Tub | B6 | 6 | Dye Wraith | worm | good | Worm | nothing hangs here: out of the same tub the copper coil rises like a cobra |
| Retort Furnace | B6 | 6 | Kiln Hermit | flasks | good | Alchemist Hermit | four colored glass retorts stand on the shell |
| Sulphur Heap | B6 | 6 | Heap Mole | sulphur | good | Sulphur Mole |  |
| Soap Pan | B6 | 6 | Dye Wraith | soap | good | Soap Wraith | yellow froth, the crutch for stirring |
| Bluestone Tanks | B6 | 6 | Vitriol Diver | bluestone | good | Bluestone Diver | blue crystals have grown on his shoulders |
| Assay Balance | B6, Mint 3 | 10 | Assayer | - | good | Assayer |  |
| Linotype | B7, Fleet Street 1 | 9 | Tape Chameleon | slug | fair | Linotype | the slanting magazine is the crest, a hot line of type the tongue; it is larger than any chameleon |
| Paper Reel | B7 | 5 | Millstone Snail | paper | good | Paper Snail | the reel is the shell, the web is the foot |
| Web Press | B7 | 5 | Mangle Toad | web | good | Web Toad | red and steel cylinders, the printed web for a tongue |
| Hand Press | B7, Citadel 2 | 9 | printing press | - | good | Iron Columbian |  |
| Type Case | B7 | 5 | Printer's Devil | - | good | Printer's Devil |  |
| Imposing Stone | B7, Fleet Street 1 | 7 | Printer's Devil | forme | good | Printer's Devil | crouches on a locked forme, and carries it as a shield |
| Drawing Table | B7 | 4 | Quill-Pig | compass | good | Draughtsman's Quill-Pig | dividers, pens, set squares and a T-square for quills |
| Guillotine | B7 | 4 | Shearjaw | wheel | good | Guillotine | the knife comes straight down, worked by a red handwheel |
| Lancashire Boiler | B8 | 6 | Kiln Hermit | boiler | good | Boiler Hermit | the boiler front with its two fires is the mouth of the shell |
| Beam Engine | B8, Citadel 2 | 11 | Melancholy Elephant | - | good | Melancholy Elephant |  |
| Flywheel | B8 | 6 | Runaway Wheel | - | good | Runaway Wheel |  |
| Riveting Bay | B8 | 5 | tank engine | redlead | good | Red Lead Bull | a boiler still without wheels, on its cradles |
| Coal Tub | B8 | 5 | Heap Mole | coal | good | Coal Mole |  |
| Valve Board | B8 | 5 | Switchboard Kraken | steam | fair | Valve Kraken | hoses and valve wheels for cords and plugs, gauges for eyes |
| Feed Pump | B8 | 5 | Melancholy Elephant | feed | good | Little Elephant | one cylinder, one flywheel: a calf |
| Wheel Lathe | B8, Railworks 2 | 9 | Old Turner | wheel | good | Wheelwright | a red driving wheel between the hands |
| Coal Wagon | B9 | 4 | Heap Mole | wagon | good | Wagon Mole | looks out of his heap, on wheels |
| Tank Engine | B9, Railworks 3 | 9 | tank engine | - | good | Viaduct Bull |  |
| Turntable Crane | B9 | 4 | Stevedore | crane | good | Crane Stevedore | little load, long jib |
| Booking Office | B9 | 4 | Invisible Hand | counter | good | Invisible Clerk | hat, gloves and a rubber stamp behind the ticket window |
| Bookstall | B9, Railworks 1 | 7 | Book Moth | news | good | News Moth | headlines on the wings |
| Signal Levers | B9 | 3 | Lamplighter | signal | good | Signalman | a semaphore arm for the pole, red and green panes in the lantern |
| Waiting Bench | B9 | 3 | Invisible Hand | bench | good | Invisible Passenger | hat, gloves and an open newspaper on a bench |
| Parcel Scales | B9 | 3 | Assayer | parcel | good | Parcel Assayer | one dial, one platform, string and brown paper |
| Bandsaw | B10, Foundry 1 | 12 | Shearjaw | saw | fair | Bandsaw | the same jaw with the blade running round two wheels |
| Organ Pipes | B10 | 8 | Walking Choir | - | good | Walking Choir |  |
| Organ Frame | B10 | 8 | Walking Choir | bellows | good | Unvoiced Choir | bare timber, three pipes and the bellows heaving inside |
| Wardrobe | B10 | 8 | Cabinet Minister | wardrobe | good | Wardrobe | the door is the profile, the sleeves reach out of it |
| Pole Lathe | B10 | 7 | Old Turner | pole | good | Bodger | the ash pole over his head for a whip |
| Veneer Press | B10 | 7 | printing press | veneer | good | Veneer Press | screws in a row, a loo table for a shield |
| Lime-Wood Angel | B10 | 7 | Unfinished Angel | - | good | Unfinished Angel |  |
| Sofa Trestles | B10 | 7 | Invisible Hand | sofa | fair | Invisible Heir | the seat is right, but it is furniture for him and not his body |
| Sack Hoist | Sorting Mills 1 | 5 | Stevedore | sacks | good | Sack Stevedore |  |
| Millstones | Sorting Mills 1 | 5 | Millstone Snail | furrows | good | Miller's Snail | pale stone, dressed with furrows |
| Stone Crane | Sorting Mills 1 | 5 | Stevedore | crane | good | Millstone Stevedore | a runner stone on the hook, lifted for dressing |
| Bolting Reel | Sorting Mills 1 | 5 | Mill Fly | silk | good | Bolting Fly | six-sided silk reels for eyes, bolting silk for wings |
| Wheat Heap | Sorting Mills 1 | 5 | Heap Mole | wheat | good | Harvest Mole |  |
| Winnowing Fan | Sorting Mills 1 | 5 | Mill Fly | fan | good | Winnowing Fly |  |
| Jigging Sieves | Sorting Mills 1 | 4 | Mill Fly | silk | fair | Sieve Fly | the mesh is there, the shaking table is not |
| Sack Scales | Sorting Mills 1 | 4 | Assayer | sacks | good | Miller's Assayer | a sack in one pan |
| Dusting Devil | Sorting Mills 2 | 5 | Mill Fly | rags | good | Dusting Devil | grey shoddy instead of white cotton |
| Wool Bins | Sorting Mills 2 | 5 | Book Moth | cloth | fair | Clothes Moth | lives in the wool, does not look like a bin |
| Baling Press | Sorting Mills 2 | 5 | printing press | bundle | good | Baling Press | 120 tons on the brow |
| Bale Crane | Sorting Mills 2 | 5 | Stevedore | bales | good | Bale Stevedore |  |
| Rag Cutters | Sorting Mills 2 | 5 | Shearjaw | rags | fair | Rag Shears | the women cut rags on fixed knives; rags hang from this jaw |
| Grading Table | Sorting Mills 2 | 4 | Book Moth | fleece | loose | Fleece Moth | wool, and somebody spoiling it; no table |
| Rag Pens | Sorting Mills 2 | 4 | Heap Mole | rags | good | Rag Mole | the heap in five colors |
| Weighbridge | Sorting Mills 2 | 4 | Assayer | parcel | fair | Weighbridge | the same platform machine with a bale on it |
| Cask Gantry | Sorting Mills 3 | 5 | Stevedore | casks | good | Cask Stevedore |  |
| Penstock | Sorting Mills 3 | 5 | Wandering Drain | gate | good | Penstock |  |
| Water Gate | Sorting Mills 3 | 5 | Wandering Drain | - | good | Water Gate | the arch stands open and the tide comes in |
| Treadwheel | Sorting Mills 3 | 5 | Runaway Wheel | treads | good | Treadwheel | timber rim and treads; at last the feet have a reason |
| Loading Barrow | Sorting Mills 3 | 5 | Stevedore | sacks | good | Wharf Stevedore |  |
| Spare Wheel | Sorting Mills 3 | 4 | Runaway Wheel | wood | good | Spare Wheel | cogs of applewood |
| Tally Crates | Sorting Mills 3 | 4 | Stevedore | crates | good | Tally Stevedore | TEA, 7 |
| Sack Truck | Sorting Mills 3 | 4 | Stevedore | sacks | good | Sack Stevedore |  |
| Stock Tickers | Shutterglass 1 | 5 | Tape Chameleon | - | good | Tape Chameleon |  |
| Board Steps | Shutterglass 1 | 5 | Lamplighter | steps | good | Board Boy | the steps are his legs, a price card in the hand |
| Crier's Rostrum | Shutterglass 1 | 4 | Cracked Bell | handbell | good | Crier's Bell | the crier in the picture rings one |
| Cashier's Cage | Shutterglass 1 | 4 | Invisible Hand | grille | good | Invisible Cashier | behind brass bars |
| Despatch Tubes | Shutterglass 1 | 4 | Walking Choir | tubes | good | Despatch Choir | brass trumpet mouths that swallow and spit out carriers |
| Trading Ring | Shutterglass 1 | 4 | Invisible Hand | crowd | good | Invisible Hand | three hats, six gloves, all bidding |
| Auction Block | Shutterglass 1 | 4 | Invisible Hand | - | good | Invisible Auctioneer | the gavel is his |
| Glass Samples | Shutterglass 1 | 4 | Millstone Snail | glass | loose | Glass Snail | it is glass, but a shelf of samples has no wheel |
| Lens Grinder | Shutterglass 2 | 5 | Old Turner | lens | good | Lens Grinder | a glass disc turning in the hands |
| Lighthouse Lens | Shutterglass 2 | 4 | lighthouse lens | - | good | Burning Glass |  |
| Portrait Studio | Shutterglass 2 | 4 | Invisible Hand | bench | good | Invisible Sitter | holds still for the picture, which will be disappointing |
| Darkroom | Shutterglass 2 | 4 | lighthouse lens | camera | fair | Darkroom Camera | the camera in red light |
| Telescope | Shutterglass 2, Citadel 2 | 9 | lighthouse lens | tube | good | Telescope | the brass draw tubes slide out of one another |
| Shutter Bench | Shutterglass 2 | 4 | lighthouse lens | - | fair | Burning Glass | the lens closes its brass shutters like lids; the bench is missing |
| Studio Camera | Shutterglass 2 | 4 | lighthouse lens | camera | good | Studio Camera | bellows, black cloth, and the flash pan in the raised foot |
| Magic Lantern | Shutterglass 2 | 4 | Lamplighter | lantern | good | Magic Lantern | it throws a ship at you |
| Batch Bins | Shutterglass 3 | 5 | Heap Mole | sand | good | Sand Mole |  |
| Pot Furnace | Shutterglass 3 | 4 | Kiln Hermit | cone | good | Glasshouse Hermit | the brick cone is the shell |
| Crown Disc | Shutterglass 3 | 4 | Millstone Snail | glass | good | Crown Glass Snail | the bull's-eye is the middle of the shell |
| Annealing Lehr | Shutterglass 3 | 4 | Kiln Hermit | - | good | Lehr Hermit |  |
| Cullet Bins | Shutterglass 3 | 4 | Heap Mole | cullet | good | Cullet Mole | green broken glass; it tinkles |
| Marver | Shutterglass 3 | 4 | Kiln Hermit | cone | loose | Gaffer Hermit | holds a blowpipe with a bubble in its tongs; the table is missing |
| Flattening Table | Shutterglass 3 | 4 | Mangle Toad | glass | fair | Flattening Toad | flattens cylinders of glass, and does it with rollers |
| Pane Crates | Shutterglass 3 | 4 | Stevedore | crates | good | Glazier Stevedore | GLASS, straw, this side up |
| Hour Bell | Big Ben 1 | 4 | Cracked Bell | - | good | Cracked Bell |  |
| Quarter Bells | Big Ben 1 | 4 | Cracked Bell | quarters | good | Four Quarters | four small ones in a row, never at the same time |
| Motion Work | Big Ben 1 | 4 | Grandfather | dial | good | Great Dial | the opal dial for a face |
| Gas Battery | Big Ben 1 | 4 | Lamplighter | jets | good | Gas Lighter | a comb of gas flames |
| Keeper's Desk | Big Ben 1 | 4 | Quill-Pig | - | good | Quill-Pig |  |
| Winding Winch | Big Ben 1 | 4 | Runaway Wheel | brass | fair | Winding Wheel | two men wind it; here it winds itself |
| Going Train | Big Ben 1 | 3 | Grandfather | flatbed | good | Going Train |  |
| Striking Train | Big Ben 1 | 3 | Grandfather | flatbed | good | Striking Train | the fly spins on its shoulder |
| Tuning Mill | Big Ben 2 | 4 | Cracked Bell | upturned | good | Upturned Bell | mouth up in the mill's frame, and shaved |
| Dial Trestle | Big Ben 2 | 4 | Grandfather | enamel | good | Unpainted Face |  |
| Regulators | Big Ben 2 | 4 | Grandfather | - | good | Grandfather |  |
| Wheel Blanks | Big Ben 2 | 4 | Runaway Wheel | brass | good | Brass Wheel |  |
| Turning Bench | Big Ben 2 | 3 | Old Turner | - | good | Old Turner |  |
| Gilding Trestles | Big Ben 2 | 3 | Grandfather | dial | good | Gilded Hands | those two giant hands are what he fences with |
| Bell Furnace | Big Ben 3 | 4 | Kiln Hermit | - | good | Bell Hermit |  |
| Casting Ladle | Big Ben 3 | 4 | Stevedore | ladle | good | Ladle Stevedore | the bait on the hook is a pot of bronze |
| Great Pendulum | Big Ben 3 | 4 | Grandfather | bones | good | Great Pendulum | swings it like a flail |
| Clock Weights | Big Ben 3 | 4 | Assayer | sacks | loose | Clock Weights | iron weights in both pans; nothing is weighed there |
| Ingot Scales | Big Ben 3 | 4 | Assayer | gold | good | Ingot Assayer | copper in one pan, tin in the other |
| Loam Mould | Big Ben 3 | 3 | Cracked Bell | loam | good | Loam Bell | a clay cope on brick feet |
| Raw Bell | Big Ben 3 | 3 | Cracked Bell | raw | good | Raw Bell | as it came out of the sand |
| Clapper Forge | Big Ben 3 | 3 | Steam Tup | anvil | good | Clapper Tup |  |
| Express Engine | Railworks 1 | 5 | tank engine | express | good | Express Bull | green, with one pair of very tall wheels |
| Coal Tender | Railworks 1 | 5 | Heap Mole | wagon | good | Tender Mole | T.U.R. on the side |
| Carriage | Railworks 1, Railworks 3 | 10 | tank engine | coach | fair | Third Class Carriage | the doors fly open one after another; no boiler and no fire |
| Mail Van | Railworks 1 | 4 | Stevedore | sacks | good | Mail Stevedore | mailbags; the van itself is left out |
| Luggage Barrow | Railworks 1 | 4 | Stevedore | trunks | good | Luggage Stevedore |  |
| Ticket Barrier | Railworks 1 | 4 | Invisible Hand | counter | good | Invisible Inspector |  |
| Lever Frame | Railworks 1 | 4 | Lamplighter | signal | good | Signalman |  |
| Boiler Cradle | Railworks 2 | 5 | tank engine | redlead | good | Tubeless Bull | the smokebox door is off and the tube holes show |
| Travelling Crane | Railworks 2 | 5 | Stevedore | crane | good | Travelling Stevedore |  |
| Steam Hammer | Railworks 2, Foundry 3 | 8 | Steam Tup | - | good | Steam Tup |  |
| Polishing Bench | Railworks 2 | 4 | Old Turner | lens | fair | Polisher | a buffing wheel in the hands |
| Paint Trestles | Railworks 2 | 4 | tank engine | redlead | fair | Unlined Bull | a tender being painted, not an engine |
| Fitters' Bench | Railworks 2 | 4 | Quill-Pig | tools | fair | Fitter's Quill-Pig | files, spanners and hammers for quills |
| Wheelsets | Railworks 2 | 4 | Runaway Wheel | iron | good | Loose Wheelset | two wheels on an axle |
| Tunnel Rings | Railworks 3 | 4 | Wandering Drain | rings | good | Iron Tunnel | bolted iron segments for bricks |
| Tunnel Shield | Railworks 3 | 4 | Wandering Drain | shield | fair | Tunnel Shield | the face is a grid of cells instead of an open mouth |
| Platform Lamp | Railworks 3 | 4 | Lamplighter | - | good | Platform Lamp |  |
| Ticket Gate | Railworks 3 | 4 | Invisible Hand | counter | good | Invisible Collector |  |
| Spoil Skip | Railworks 3 | 4 | Heap Mole | wagon | good | Skip Mole |  |
| Pumping Engine | Railworks 3 | 4 | Melancholy Elephant | feed | good | Tunnel Elephant |  |
| Banana Grove | Kew 1 | 5 | Titan Arum | banana | good | Banana Titan | long torn leaves, and a bunch swung like a mace |
| Great Palm | Kew 1 | 5 | Titan Arum | palm | good | Great Palm |  |
| Spiral Stair | Kew 1 | 4 | Spinning Jenny | stair | good | Spiral Jenny | the treads fan out round the newel: her skirt |
| Fern Grotto | Kew 1 | 4 | Wandering Drain | grotto | good | Fern Grotto | a mossy rock mouth with fronds for lashes |
| Cycad Trolley | Kew 1 | 4 | Stevedore | plant | good | Cycad Porter | a tub plant that has itself wheeled about |
| Orchid Stand | Kew 1 | 4 | Titan Arum | orchid | good | Orchid | three heads on thin stems |
| Lily Pool | Kew 1 | 4 | Dye Wraith | lily | good | Lady of the Lilies | a stone basin, a dress of pads and roots, one white flower |
| Cactus Rockery | Kew 1 | 4 | Quill-Pig | cactus | good | Cactus Quill-Pig | green, round, and the quills are its own |
| Herbarium | Kew 2 | 5 | Book Moth | pressed | good | Pressed Moth | dried flowers on the wings, with labels |
| Titan Arum | Kew 2 | 5 | Titan Arum | - | good | Titan Arum |  |
| Seed Drawers | Kew 2 | 4 | Cabinet Minister | seeds | good | Seed Minister | something has sprouted in the upper drawer |
| Wardian Cases | Kew 2 | 4 | Vitriol Diver | ferns | good | Fern Diver | the helmet is a glass case, with a climate of its own |
| Cloche Frame | Kew 2 | 4 | Cracked Bell | glass | good | Glass Bell | "cloche" is French for a bell; a seedling for a clapper |
| Grafting Bench | Kew 2 | 4 | Shearjaw | - | loose | Grafting Shears | knives are used there, though none so large |
| Microscopes | Kew 2 | 4 | lighthouse lens | scope | good | Microscope | short brass tube, bent double over a slide |
| Potting Bench | Kew 2 | 4 | Heap Mole | earth | fair | Potting Mole | trowels for paws; the bench is missing |
| Root Cellar | Kew 3 | 5 | Heap Mole | earth | good | Root Mole | roots hang from him |
| Copper Still | Kew 3, Citadel 2 | 8 | pot still | - | good | Copper Swan |  |
| Percolators | Kew 3 | 4 | pot still | glass | fair | Percolator | funnels and flasks; four drip in a row there |
| Saddle Boiler | Kew 3 | 4 | Kiln Hermit | boiler | good | Saddle Hermit |  |
| Petal Baskets | Kew 3 | 4 | Heap Mole | petals | good | Petal Mole | the only one that smells pleasant |
| Perfume Bench | Kew 3 | 4 | pot still | glass | good | Perfume Still | small, glass, and vain |
| Apothecary | Kew 3 | 4 | Cabinet Minister | seeds | good | Apothecary | forty drawers and a mortar |
| Circulating Pump | Kew 3 | 4 | Melancholy Elephant | feed | good | Hothouse Elephant |  |
| Governor's Fire | Ledger Vaults 1 | 5 | Kiln Hermit | marble | good | Governor's Hermit | a marble chimneypiece for a shell, a clock on top |
| Cashiers' Grille | Ledger Vaults 1 | 5 | Invisible Hand | grille | good | Invisible Cashier |  |
| Bullion Balance | Ledger Vaults 1 | 4 | Assayer | gold | good | Bullion Assayer |  |
| Cashier's Rostrum | Ledger Vaults 1 | 4 | Invisible Hand | - | good | Chief Cashier |  |
| Merchants' Globe | Ledger Vaults 1 | 4 | lighthouse lens | globe | good | Merchants' Globe |  |
| Round Settee | Ledger Vaults 1 | 4 | Invisible Hand | bench | good | Invisible Client |  |
| Writing Table | Ledger Vaults 1 | 4 | Quill-Pig | - | good | Quill-Pig |  |
| Bullion Chest | Ledger Vaults 1 | 4 | Vault Tortoise | chest | good | Bullion Tortoise | oak and iron bands for a shell |
| Pneumatic Tubes | Ledger Vaults 2, Telegraph 1 | 10 | Walking Choir | tubes | good | Pneumatic Choir |  |
| Labelled Drawers | Ledger Vaults 2 | 4 | Cabinet Minister | - | good | Cabinet Minister |  |
| Ledger Racks | Ledger Vaults 2 | 4 | Book Moth | ledger | good | Ledger Moth | red leather, ruled pages, always balanced |
| Stock Ticker | Ledger Vaults 2 | 4 | Tape Chameleon | - | good | Tape Chameleon |  |
| Ledger Desk | Ledger Vaults 2 | 4 | Quill-Pig | - | good | Ledger Quill-Pig |  |
| Double Desk | Ledger Vaults 2 | 4 | Quill-Pig | double | fair | Double Quill-Pig | two, back to back, checking each other |
| Copying Press | Ledger Vaults 2 | 4 | printing press | copy | good | Copying Press | brass balls on the bar are its fists |
| Gold Racks | Ledger Vaults 3 | 5 | Cabinet Minister | gold | fair | Gold Minister | open shelves instead of drawers; he keeps a straight face |
| Strong Room | Ledger Vaults 3 | 4 | Vault Tortoise | gold | good | Golden Tortoise | the scutes are ingots |
| Vault Door | Ledger Vaults 3 | 4 | Vault Tortoise | - | good | Vault Tortoise |  |
| Coin Cage | Ledger Vaults 3 | 4 | Invisible Hand | grille | good | Invisible Teller |  |
| Strongboxes | Ledger Vaults 3 | 4 | Vault Tortoise | chest | good | Strongbox Tortoise |  |
| Coin Table | Ledger Vaults 3 | 4 | Invisible Hand | counter | good | Invisible Teller | counts, and does not like to be interrupted |
| Gold Trolley | Ledger Vaults 3 | 4 | Stevedore | gold | good | Bullion Stevedore | ingots; his knees show it |
| Safe Bench | Ledger Vaults 3 | 4 | Vault Tortoise | safe | good | Safe Tortoise | green, square, the door with one brass handle |
| Transit Circle | Greenwich 1 | 5 | Runaway Wheel | circle | fair | Transit Circle | the divided circle runs; the telescope in it is a spoke |
| Great Refractor | Greenwich 1 | 5 | lighthouse lens | tube | good | Great Refractor |  |
| Photoheliograph | Greenwich 1 | 4 | lighthouse lens | camera | good | Sun Camera |  |
| Sidereal Clock | Greenwich 1 | 4 | Grandfather | - | good | Sidereal Grandfather | four minutes fast every day |
| Comet Seeker | Greenwich 1 | 4 | lighthouse lens | tube | good | Comet Seeker |  |
| Spectroscope | Greenwich 1 | 4 | Lamplighter | lantern | good | Spectroscope | throws a rainbow through a prism |
| Celestial Globe | Greenwich 1 | 4 | lighthouse lens | globe | good | Celestial Globe |  |
| Chart Table | Greenwich 1 | 4 | Quill-Pig | compass | good | Navigator's Quill-Pig |  |
| Chronometers | Greenwich 2 | 5 | Cabinet Minister | watches | good | Minister of Time | a watch in every drawer, no two agree |
| Great Globe | Greenwich 2 | 4 | lighthouse lens | globe | good | Great Globe | the paper gores are not all pasted on |
| Rating Oven | Greenwich 2 | 4 | Kiln Hermit | - | fair | Rating Hermit | an oven for watches, much cooler than the others |
| Sextant Bench | Greenwich 2 | 4 | lighthouse lens | theodolite | good | Sextant |  |
| Packing Table | Greenwich 2 | 4 | Stevedore | crates | good | Navy Stevedore | H.M.S. TERN |
| Ship's Compass | Greenwich 2 | 4 | Grandfather | compass | good | Ship's Compass | binnacle for a case, the needle for a sword, two iron balls at the shoulders |
| Dividing Engine | Greenwich 2 | 4 | Old Turner | plate | good | Dividing Engine |  |
| Chart Library | Greenwich 3 | 5 | Cabinet Minister | charts | good | Chart Minister | rolled charts stick out of him, long and short |
| Tide Predictor | Greenwich 3 | 4 | Difference Engine | tide | fair | Tide Predictor | pulleys and a cord for the figure wheels; it calculates, that is what counts |
| Grand Orrery | Greenwich 3 | 4 | lighthouse lens | orrery | good | Grand Orrery | the sun is the eye, the planets go round the head |
| Seismograph | Greenwich 3 | 4 | Tape Chameleon | trace | good | Seismograph | the tongue is a trembling line |
| Almanac Press | Greenwich 3 | 4 | printing press | - | good | Almanac Press |  |
| Logarithm Desk | Greenwich 3 | 4 | Quill-Pig | double | good | Logarithm Quill-Pig |  |
| Computers' Table | Greenwich 3 | 4 | Invisible Hand | crowd | fair | Invisible Computers | two pairs of gloves at one sum; the table is only furniture |
| Tumbling Drum | Mint 1 | 5 | Runaway Wheel | drum | good | Tumbling Drum |  |
| Lever Press | Mint 1 | 4 | Steam Tup | lever | good | Lever Tup | a flywheel at the shoulder |
| Beam Press | Mint 1 | 4 | Melancholy Elephant | press | good | Minting Elephant | the beam nods, a coin is struck under the foot |
| Inspection Band | Mint 1 | 4 | Tape Chameleon | coins | good | Inspection Band | the tongue is a band of sovereigns |
| Treasure Trolley | Mint 1 | 4 | Vault Tortoise | chest | good | Treasure Tortoise |  |
| Bag Scales | Mint 1 | 4 | Assayer | gold | good | Bag Assayer |  |
| Tellers' Table | Mint 1 | 4 | Invisible Hand | counter | good | Invisible Teller |  |
| Coin Balances | Mint 1 | 4 | Assayer | gold | good | Coin Assayer |  |
| Rolling Mill | Mint 2, Foundry 3 | 9 | Mangle Toad | steel | good | Rolling Toad | red-hot tongue, and it gets longer |
| Finishing Rolls | Mint 2 | 4 | Mangle Toad | cold | good | Finishing Toad | a cold bright strip, coiled up behind |
| Blank Cutter | Mint 2 | 4 | Steam Tup | lever | good | Cutting Tup |  |
| Annealing Furnace | Mint 2 | 4 | Kiln Hermit | - | good | Annealing Hermit |  |
| Scissel Bundles | Mint 2 | 4 | Stevedore | scissel | good | Scissel Stevedore | bundles of strip full of round holes |
| Die Bench | Mint 2 | 4 | Steam Tup | anvil | fair | Die-Sinker's Tup | works by the blow, but the bench is a quiet one |
| Reducing Machine | Mint 2 | 4 | Old Turner | plate | fair | Reducing Machine | copies you, smaller; the pantograph arm would have to be added |
| Edge Marker | Mint 2 | 4 | Runaway Wheel | brass | fair | Edge Marker | a milled rim; the machine's table is missing |
| Crucible Shelf | Mint 3 | 5 | Cabinet Minister | gold | loose | Crucible Minister | shelves of pots instead of drawers |
| Pot Furnaces | Mint 3 | 4 | Kiln Hermit | bench | fair | Melting Hermit | those furnaces are holes in the floor, and he carries his |
| Ingot Moulds | Mint 3 | 4 | Stevedore | ladle | good | Pouring Stevedore |  |
| Ingot Room | Mint 3 | 4 | Vault Tortoise | gold | good | Ingot Tortoise | behind bars, and heavier than the bars |
| Ash Sieves | Mint 3 | 4 | Heap Mole | ash | good | Ash Mole | sifts itself for gold |
| Acid Flasks | Mint 3 | 4 | Vitriol Diver | flasks | good | Aqua Fortis Diver | a glass flask for a helmet |
| Assay Muffle | Mint 3 | 4 | Kiln Hermit | - | good | Muffle Hermit | a small one |
| Editor's Desk | Fleet Street 1 | 4 | Quill-Pig | - | good | Editor's Quill-Pig |  |
| Type Cases | Fleet Street 1 | 4 | Printer's Devil | - | good | Printer's Devil |  |
| Galley Press | Fleet Street 1 | 4 | printing press | - | good | Galley Press |  |
| File Stand | Fleet Street 1 | 4 | Book Moth | news | good | News Moth |  |
| Typewriters | Fleet Street 1 | 4 | Tape Chameleon | keys | good | Typewriter | type bars for a crest, the ribbon for a tongue |
| Engraver's Block | Fleet Street 1 | 4 | Printer's Devil | graver | fair | Engraver's Devil | gravers for claws, a wood block under the arm; the lamp globe is missing |
| Reel Stand | Fleet Street 2 | 4 | Millstone Snail | paper | good | Paper Snail |  |
| Rotary Press | Fleet Street 2 | 4 | Mangle Toad | web | good | Lightning Toad |  |
| Folder | Fleet Street 2 | 4 | Book Moth | sheet | good | Folded Moth |  |
| Despatch Chute | Fleet Street 2 | 4 | Stevedore | papers | good | Despatch Stevedore |  |
| Plate Truck | Fleet Street 2 | 4 | Vault Tortoise | plates | good | Stereo Tortoise | curved printing plates, which are a shell already |
| Flatbed Press | Fleet Street 2 | 3 | printing press | bundle | fair | Flatbed Press | platen and no cylinder |
| Bundle Trolley | Fleet Street 2 | 3 | Stevedore | papers | good | Gazette Stevedore |  |
| Mill Engine | Fleet Street 3 | 4 | Melancholy Elephant | - | good | Fleet Street Elephant |  |
| Casting Box | Fleet Street 3 | 4 | Kiln Hermit | - | fair | Stereo Hermit | the pot of type metal stands on the shell; the curved mould is missing |
| Reel Stack | Fleet Street 3 | 4 | Millstone Snail | paper | good | Paper Snail |  |
| Paper Vat | Fleet Street 3 | 4 | Dye Wraith | white | good | Pulp Wraith | wet paper, deckle edges |
| Ink Vats | Fleet Street 3 | 4 | Dye Wraith | black | good | Ink Wraith |  |
| Plate Shaver | Fleet Street 3 | 4 | Shearjaw | wheel | fair | Plate Shaver | a blade, but a planing one |
| Reel Bogie | Fleet Street 3 | 3 | Millstone Snail | paper | good | Paper Snail |  |
| Hollander Beater | Fleet Street 3 | 3 | Mangle Toad | winch | good | Hollander Toad | the bladed roll in its oval tub |
| Switchboard | Telegraph 1 | 5 | Switchboard Kraken | - | good | Switchboard Kraken |  |
| Needle Telegraph | Telegraph 1 | 5 | Grandfather | needles | good | Needle Telegraph | a gothic case with two needles that spell out insults |
| Morse Inker | Telegraph 1 | 5 | Tape Chameleon | - | good | Morse Chameleon | dots and dashes on the tongue |
| Duty Desk | Telegraph 1 | 4 | Quill-Pig | - | good | Duty Quill-Pig |  |
| Dial Telegraph | Telegraph 1 | 4 | Grandfather | needles | good | Dial Telegraph |  |
| Hughes Printer | Telegraph 1 | 4 | Tape Chameleon | keys | good | Hughes Printer | black and white piano keys along the back |
| Message Counter | Telegraph 1 | 4 | Invisible Hand | counter | good | Invisible Messenger |  |
| Steam Engine | Telegraph 2 | 5 | Melancholy Elephant | - | fair | Boiler House Elephant | the engine stands upright and has no beam |
| Dynamo | Telegraph 2 | 5 | Steam Tup | coils | good | Dynamo Tup | the horns are wound with copper: an electromagnet that pulls before it butts |
| Switch Panel | Telegraph 2 | 5 | Switchboard Kraken | marble | good | Marble Kraken | knife switches, three meters |
| Daniell Cells | Telegraph 2 | 5 | Vitriol Diver | bluestone | fair | Battery Diver | the right blue vitriol; the racks of jars are missing |
| Winding Bench | Telegraph 2 | 4 | Spinning Jenny | copper | good | Copper Jenny |  |
| Arc Lamp | Telegraph 2 | 4 | Lamplighter | arc | good | Arc Lamp | two carbons and a light nobody can look at |
| Galvanometers | Telegraph 2 | 4 | Grandfather | needles | fair | Galvanometer | dial and needle without a case |
| Vitriol Tub | Telegraph 2 | 4 | Dye Wraith | vitriol | good | Vitriol Wraith |  |
| Stranding Machine | Telegraph 3 | 5 | Spinning Jenny | copper | good | Stranding Jenny | six bobbins on arms go round her |
| Rubber Press | Telegraph 3 | 5 | printing press | standing | good | Rubber Press | hydraulic, squeezes a black tongue |
| Cable Tank | Telegraph 3 | 5 | Switchboard Kraken | cable | good | Cable Kraken | rises out of the tank, coil on coil |
| Cable Sheave | Telegraph 3 | 5 | Runaway Wheel | iron | good | Cable Sheave |  |
| Wire Drawbench | Telegraph 3 | 4 | Mangle Toad | cold | fair | Drawbench Toad | it pulls through a hole, not between rollers |
| Tar Trough | Telegraph 3 | 4 | Dye Wraith | black | good | Tar Wraith | the ink one, slower |
| Test Bench | Telegraph 3 | 4 | Switchboard Kraken | - | fair | Test Kraken | the cords and plugs are right, the bench is not |
| Buoy Store | Telegraph 3 | 4 | Cracked Bell | buoy | good | Bell Buoy | red, conical, rolls on its keel and rings |
| Drawing Board | Foundry 1 | 4 | Quill-Pig | compass | good | Draughtsman's Quill-Pig |  |
| Wheel Pattern | Foundry 1 | 4 | Runaway Wheel | wood | good | Wooden Wheel |  |
| Pattern Lathe | Foundry 1 | 4 | Old Turner | - | good | Pattern Turner |  |
| Tracing Desk | Foundry 1 | 4 | Invisible Hand | crowd | fair | Invisible Tracers | two people draw there; only their gloves are left |
| Lofting Board | Foundry 1 | 4 | Quill-Pig | compass | good | Lofting Quill-Pig | chalk and string |
| Column Trestles | Foundry 1 | 3 | Unfinished Angel | column | fair | Unfinished Column | still a turned post up to the waist |
| Varnish Bench | Foundry 1 | 3 | Quill-Pig | brushes | good | Varnisher's Quill-Pig | wet brushes for quills |
| Sand Mill | Foundry 2 | 4 | Millstone Snail | - | good | Sand Snail |  |
| Cupola | Foundry 2 | 4 | Kiln Hermit | cupola | good | Cupola Hermit | a stack twice its own height |
| Crane Ladle | Foundry 2 | 4 | Stevedore | ladle | good | Ladle Stevedore |  |
| Finished Castings | Foundry 2 | 4 | Lamplighter | iron | good | Cast-Iron Lamp | two of those castings are lamp posts |
| Core Bench | Foundry 2 | 4 | Heap Mole | sand | loose | Core Mole | the sand is right, the cores are not |
| Moulding Flask | Foundry 2 | 4 | Vault Tortoise | flask | good | Moulding Tortoise | the ribbed iron box is the shell, rammed sand inside |
| Shake-Out Pit | Foundry 2 | 3 | Heap Mole | sand | good | Shake-Out Mole | burnt sand, still glowing underneath |
| Grindstone | Foundry 2 | 3 | Millstone Snail | - | good | Grindstone Snail | sparks where it touches the floor |
| Puddling Furnace | Foundry 3 | 4 | Kiln Hermit | - | good | Puddling Hermit |  |
| Porter Bar | Foundry 3 | 4 | Steam Tup | anvil | good | Forge Tup |  |
| Nailers' Hearth | Foundry 3 | 4 | Kiln Hermit | - | good | Nailer Hermit | a small open hearth |
| Smith's Anvil | Foundry 3 | 4 | Steam Tup | anvil | good | Anvil Tup | the anvil's horn is one of his |
| Anchor Blocks | Foundry 3 | 3 | Stevedore | anchor | good | Anchor Stevedore | an anchor on the hook |
| Chain Forge | Foundry 3 | 3 | Switchboard Kraken | chain | good | Chain Kraken | links for cords, shackles for plugs |
| Mosaic Scaffold | Citadel 1 | 5 | Lamplighter | steps | good | Mosaicist | a scaffold on legs, gold tesserae in the lantern |
| Great Organ | Citadel 1 | 5 | Walking Choir | gilt | good | Great Organ |  |
| Organ Bellows | Citadel 1 | 5 | Walking Choir | bellows | good | Organ Bellows |  |
| Pulpit | Citadel 1 | 5 | Invisible Hand | - | good | Invisible Preacher |  |
| Tesserae Trays | Citadel 1 | 4 | Vault Tortoise | mosaic | good | Mosaic Tortoise |  |
| Marble Star | Citadel 1 | 4 | Unfinished Angel | marble | loose | Marble Angel | the material is right; the star lies in the floor |
| Choir Stalls | Citadel 1 | 4 | Walking Choir | - | fair | Choir | they sing, but there it is boys and not pipes |
| Eagle Lectern | Citadel 1 | 4 | Unfinished Angel | eagle | good | Brass Eagle | the same wings in brass, a book between them |
| Great Clock | Citadel 2 | 5 | Grandfather | dial | good | Great Clock |  |
| Model Engine | Citadel 2 | 4 | tank engine | express | good | Model Bull | under glass, and proud of it |
| Porcelain Vase | Citadel 2 | 4 | Spinning Jenny | china | good | China Figurine | blue and white; do not drop |
| Sheer Legs | Citadel 3 | 5 | Stevedore | crane | good | Mason's Stevedore | a block of stone on the hook |
| Nelson's Tomb | Citadel 3 | 5 | Unfinished Angel | marble | good | Admiral's Angel | a mourner who keeps watch, not the man himself |
| Wellington's Tomb | Citadel 3 | 5 | Unfinished Angel | effigy | good | Duke's Sentinel | a mourner in iron who keeps watch, not the man himself |
| Treasury Gates | Citadel 3 | 5 | Vault Tortoise | - | fair | Treasury Tortoise | bars and bolts; a gate makes no shell |
| Brass Rubbing | Citadel 3 | 4 | Book Moth | rubbing | good | Rubbed Moth | a knight in black wax on each wing |
| Carved Capital | Citadel 3 | 4 | Unfinished Angel | column | good | Corinthian Angel | acanthus up to the waist |
| Knight's Effigy | Citadel 3 | 4 | Unfinished Angel | effigy | good | Stone Knight | gets up from the slab, folds the hands again after |
| Plate Chest | Citadel 3 | 4 | Vault Tortoise | chest | good | Plate Tortoise |  |

## 6. Hope Brewery

The thirteenth district, on three floors of eight. The eight machines of a floor have eight different pictures: eleven bodies are new, twelve are variants, and the Grain Hoist takes the
Stevedore with his sacks. The very last problem of a floor
is its boss: the floor's grandest creature comes back, larger. Sparge Arms gets the Mash Hippo, the Excise Desk Old Copper, the Cask Washer the Night Porter.

| Floor | Machine | Creature | File |
|---|---|---|---|
| 1 | Grain Hoist | Grain Stevedore | stevedore_sacks |
| 1 | Barley Steep | Barley Wraith | wraith_barley |
| 1 | Malt Kiln | Malt Hermit | crab_kiln |
| 1 | Malt Mill | Malt Toad | mangle_malt |
| 1 | Hop Pockets | **Hop Goblin** | hop |
| 1 | Grist Hopper | **Grist Stork** | grist |
| 1 | Mash Tun | **Mash Hippo** | mash |
| 1 | Sparge Arms | Sparge Dancer | dancer_sparge |
| 2 | Brewing Copper | **Old Copper** | copper |
| 2 | Hop Back | Hop Mole | mole_hops |
| 2 | Wort Cooler | **Wort Hog** | wort |
| 2 | Fermenting Vat | **Barmy King** | vat |
| 2 | Yeast Press | Yeast Press | press_yeast |
| 2 | Skimming Trough | **Foam Skater** | skimmer |
| 2 | Ice Machine | Frost Mammoth | elephant_ice |
| 2 | Excise Desk | Excise Quill-Pig | quill_excise |
| 3 | Porter Tun | **Night Porter** | tun |
| 3 | Lager Vault | Lager Hermit | crab_lager |
| 3 | Brewery Engine | **Iron Dray** | dray |
| 3 | Cooper's Block | Cooper's Bloom | arum_stave |
| 3 | Racking Cocks | **Racking Cockerel** | cocks |
| 3 | Bottling Wheel | Bottling Wheel | wheel_bottle |
| 3 | Corking Machine | **Corking Woodpecker** | corker |
| 3 | Cask Washer | Cask Tortoise | tortoise_cask |

### The new bodies

- **Hop Goblin** (`hop`). A tall linen pocket stuffed with hops, slit open for a grin, hop bines for arms and legs, a stencil of the brewery on the belly.
  Outline: a tall lumpy sack on thin twining legs, tendrils curling. Idle: he treads himself full, sinking and rising. Strike: a bine whips out and slaps.
  Fall: the seam goes, green hops pour out, the empty sack folds over the heap.
- **Grist Stork** (`grist`). The hopper is the body, its iron frame the two long legs, the chute the bill, the slide gate the bill's tip. Outline: a funnel
  high on stilts with a long bill, the leggiest of all. Idle: shifts to one leg, grist trickles, the gate clicks. Strike: the bill pecks down in a gush of
  grist. Fall: the legs give way one joint after the other, and the hopper empties over its own feet.
- **Mash Hippo** (`mash`). The round tun is the body, the copper dome the upper jaw, the rakes the teeth, going round. Outline: very wide and low, with a mouth
  that opens to half his height; small brass ears, eyes on top of the dome. Idle: the rakes turn, steam at the lip, an ear flicks. Strike: a huge yawn, then
  the dome comes down. Fall: he boils over, the lid settles, the rakes stop, one bubble.
- **Old Copper** (`copper`). A brewing copper is a kettle, and a copper is a policeman: the dome is his helmet, the man-hole lid the badge on it, the flue a
  whistle at the back, the furnace door his glowing moustached mouth, a mash paddle his truncheon. Outline: a stout bobby with a tall domed helmet. Idle: bends his
  knees, evening all; the fire glows. Strike: whistle, then the truncheon. Fall: the fire goes out, the helmet slides over his eyes, he sits.
- **Wort Hog** (`wort`). A warthog of tin pipes: the corrugated cooler makes his ribs, amber wort runs down them from pipe to pipe into the tray that is his
  belly, brass taps for tusks, a row of drip funnels for the mane. Outline: low, heavy head, high shoulders, thin tail straight up. Idle: the wort runs, he
  paws. Strike: a charge, tusks first. Fall: springs a leak, slides on his own wort, legs out.
- **Barmy King** (`vat`). Barm is the foam on beer, and it makes one barmy. A tall oak vat with a towering crown and beard of cream foam that never stops
  growing, a long thermometer for a scepter, a mad and merry face between the hoops. Outline: a tall cylinder under a cloud. Idle: the foam swells and drips, he
  blows it off his eyes. Strike: he slings his beard. Fall: the foam collapses, he is thin and bald without it, the hoops drop.
- **Foam Skater** (`skimmer`). A pond skater of slate and rail: he stands on the trough on four long thin legs, a paddle on each arm, and skims. Outline: wide
  and very flat, all legs and reflections. Idle: glides a little left and right, the paddles skim in turn. Strike: shoots along the rail and claps the paddles.
  Fall: the surface gives, the legs go four ways, foam closes over him.
- **Night Porter** (`tun`). A tun of porter, and a porter of the night: the giant upright cask in a porter's cap and brass buttons, the tap his red nose, the
  ladder a watch chain down his front, a bunch of keys and a lantern. Outline: the biggest of all, a cask on short legs. Idle: dozes on his feet, the nose drips, he
  jerks awake. Strike: the belly bumps, the lantern swings. Fall: the bung flies, he runs empty, the staves fall open like a flower.
- **Iron Dray** (`dray`). The beam engine as a brewer's shire horse: the beam is neck and head and nods with every stroke, the flywheel his haunch, connecting
  rods for legs, brushes for the feathered hooves, brasses on the harness, brewery green. Outline: a tall horse, no other creature is one. Idle: the
  beam nods, a hoof scrapes. Strike: rears and stamps. Fall: the piston sighs, he kneels, then lies like a tired horse, the wheel turns out.
- **Racking Cockerel** (`cocks`). Brass taps are cocks. A cockerel whose neck and beak are a big brass tap, the lever his comb, the body a small cask on the
  stillage, a fan of smaller taps for a tail. Outline: proud chest, comb, a tail fan high at the back. Idle: struts on the spot, a drip from the beak. Strike:
  crows, then pecks with a jet of ale. Fall: runs dry, coughs one drop, topples off the stillage, feet up.
- **Corking Woodpecker** (`corker`). The corking machine is a post with a lever: the post is his tree, the long lever head his hammering beak, corks for a
  red-topped crest, the basket of corks his nest. Outline: a post with a bird clinging to it, leaning far back. Idle: takes aim, tap, tap, looks round. Strike: leans right
  back and drives a cork out at the hero. Fall: drums himself loose, slides down the post into the basket, corks bounce.

### The variants

- `wraith_barley` (c): out of a square lead cistern rises wet, gold barley instead of cloth. `crab_kiln` (p): the shell is the brick malt kiln with its cowl turning. `mangle_malt` (p): green
  iron frame, fluted rollers for lips, a wooden hopper for a hat, crushed malt for a tongue. `dancer_sparge` (p): her skirt is the perforated copper arms, and they rain.
- `mole_hops` (c): the heap is spent green hops in a copper strainer. `press_yeast` (p): a screw press, a stack of cloths, cream squeezing out. `elephant_ice` (p): pale blue and
  shaggy with frost, icicles for tusks, frosted coils along the flank. `quill_excise` (p): mahogany, with saccharometers and glass tubes for quills, a till that locks.
- `crab_lager` (p): the shell is a stone arch full of casks and blue ice. `arum_stave` (p): splayed pale staves for a collar, the cresset's fire for a spike, an adze for a leaf. `wheel_bottle` (p):
  green bottles for legs, and the strike pops the corks. `tortoise_cask` (p): a cask on its side for a shell, chains and hot steam, the cask's head for a face.

## 7. Loving Cup Pottery

The fourteenth district, on three floors of eight. Nothing was drawn for it: every machine borrows a picture that is there, under a title of its own, and the eight of
a floor have eight different ones. The Bottom Knocker was a real trade, the man who beat out the bottoms of saggars. The last problem of a floor is its boss: the
Handle Bench gets the Invisible Handlers, the Coal Tram the Great Bottle Oven, the Loving Cup the Elephant in the China Shop.

| Floor | Machine | Creature | File |
|---|---|---|---|
| 1 | Clay Blunger | Slip Wraith | wraith_white |
| 1 | Filter Press | Clay Squeezer | press_yeast |
| 1 | Pug Mill | Pug Toad | mangle_malt |
| 1 | Throwing Wheel | Kick Wheel | wheel |
| 1 | Wedging Bench | Wedging Ram | tup |
| 1 | Jigger Wheel | Plate Turner | turner_plate |
| 1 | Slip Moulds | Mould Tortoise | tortoise |
| 1 | Handle Bench | Invisible Handler | hand |
| 2 | Drying Stove | Stove Bloom | arum_stave |
| 2 | Biscuit Oven | Bottle Hermit | crab_cone |
| 2 | Glost Oven | Glost Worm | wraith_worm |
| 2 | Saggar Bungs | Saggar Serpent | drain_rings |
| 2 | Saggar Bench | Bottom Knocker | tup_anvil |
| 2 | Glaze Tub | Glaze Diver | diver_lime |
| 2 | Heat Gauge | Heat Marshal | clock_dial |
| 2 | Coal Tram | Coal Heaver | mole |
| 3 | Transfer Press | Transfer Toad | mangle |
| 3 | Muffle Kiln | Enamel Hermit | crab_kiln |
| 3 | Gilding Wheel | Gilding Dancer | dancer_ring |
| 3 | Plate Dresser | China Cabinet | cabinet |
| 3 | Burnishing Bench | Gold Miser | balance_gold |
| 3 | Enamel Palettes | Brush Hedgehog | quill |
| 3 | Straw Crate | Crate Stevedore | stevedore_crates |
| 3 | Loving Cup | Upturned Cup | bell |
