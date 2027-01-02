# The pub

Builds the Reliaburger pub from numbers: one file for pictures and films, and a lighter copy to walk through in a browser. What is where, and the rules for pictures taken in it: `../../models/pub/README.md`.

```
./make.sh start [folder]                # on any machine, after `python3 work.py start`: fetches the tools, unpacks the kit, makes what is missing or old
./make.sh pictures                      # posters, screens, signs, rugs (Chrome sets the type)
./make.sh pub                           # models/pub/pub.blend
./make.sh photo kitchen,gravys-bed      # pictures by the names in cameras.py, into models/pub/raw
./make.sh photo all                     # every one of them, the four plans too. Half an hour
./make.sh check                         # after a change: what touches nothing, what stands inside something else
./make.sh maps                          # the plans with names on them, and small copies of the pictures, into models/pub/angles
./make.sh walk                          # the browser version, full and simple. About three quarters of an hour
./make.sh shot pub-bar-35mm.png         # a picture or film taken with the camera of the browser version, taken again in the film version
./make.sh clip                          # Scrappy at work and Gravy asleep, filmed in the film version, twelve pictures a second. `clip check` asks whether he runs into anything
./make.sh look                          # photographs it: every room, six window widths; `look spots` goes to random places
./make.sh kit                           # packs it for the other machines; `walk` does that by itself
./make.sh serve                         # look at it on http://localhost:8000
```

It needs Gravy's lying figure (`../gravy/make.sh actor lying`, ten minutes and up to 25 GB of memory), the brass telescope (`../props`) and the old typefaces that `../../fetch-tools.sh` brings. `start` sees to all of it.

| File | What |
|---|---|
| `plan.py` | Every measurement of the house. Change a number here and all of it moves along. |
| `shell.py`, `street.py` | The building without its furniture, and London around it. |
| `bar.py`, `kitchen.py`, `cellar.py`, `rooms.py`, `bath.py`, `attic.py` | What belongs to each room. |
| `things.py`, `canon.py`, `lived.py` | Things that stand in more than one room; things taken from the pictures of the deck; what people leave lying about. |
| `bench.py` | Things from the model maker's own desk, used as they are: a heat sink as a radiator, floppy disks as beer mats, a key from a keyboard as a footstool, reels of thread with a button on top as bar stools, lollipop sticks as the front of the bar, slices of a branch as table tops, a glowing wire along the ribs of the cellar, a record as the stage the robot is built on, thimbles and a table tennis ball as lamps, matchboxes as a chest of drawers, pencils as the legs of a desk, a coil of rope as a rug. Gravy's blanket is knitted here too (`knitted`), every stitch two strands of yarn. |
| `gravy-underside.npz` | How high Gravy's belly and legs are over every spot of his bed. `canon.py` measures it from his model when the film house is built; his cushion is pressed by it, so that he lies in it and not on it. He himself is never changed. |
| `fire.py` | Fire of clay: flames, logs, embers, stones, candles. |
| `scrappy.py`, `act.py` | The robot who cooks and carries: every piece of him, made after the slides, and his round through the ground floor as a list of poses, twelve a second. His face is a panel of small lamps under glass (`MOODS` in `pictures.py`); eyes are plain glowing shapes that move and squeeze, never with an iris. |
| `alive.py`, `clip.py` | What moves in the finished house: Scrappy, the swing door, Gravy's breath. `clip.py` films it. |
| `carve.py` | Wood that was really cut: hollows, strokes of a gouge, nicks, cracks, knocked-off edges, all of it shape in the film version. The light version takes the same strokes from one carved sheet of six metres. |
| `masonry.py` | Brickwork from single bricks of clay with pressed-in mortar, on flat walls, round an arch or over a vault; tiles and flagstones the same way. Film version only. |
| `kit.py`, `stuff.py` | How to make a board, a turned leg, a pipe, a letter; and 40-odd materials, worked out from the place in metres, without a single photograph. |
| `settle.py` | Three hundred years on wet ground: at the end the whole house sinks and leans by two or three centimetres, and everything in it goes along. Just before that, `hold` moves what hangs or stands loose until it touches what carries it. |
| `light.py`, `cameras.py`, `shoot.py` | The time of day, where the camera stands, the pictures. The bedrooms have a sun of their own (`sun_inside`): the houses across the street would block the real one, so it does not see them, and it lights nothing but the rooms upstairs. |
| `lens.py`, `shot.py` | The lens that treats the pub as a small model; a shot from the browser camera, taken again in the film version. |
| `pictures.py` | Everything flat. The dates on the posters are true; the history of the house before 2014 is made up. |
| `maps.py` | Puts the names on the plans. |
| `check.py`, `known.txt` | Finds what floats and what runs into something. The list holds the pairs that were looked at and are right, such as a bulb in its globe; `./make.sh check --keep` writes it anew. |
| `carry.py` | Moving to another machine: the kit, and the note of which house a file was made from, so that nobody works on an old one. |
| `look.py` | Walks through the browser version and photographs it. |
| `walk.py`, `eyes.py`, `web.py` | The browser version: where one can walk, what can be seen from there (the rest is thrown away), the light baked into one or two pictures a room, sixteen bytes a corner. And the simple version: the whole house as shapes and flat colours in one file of about 1.5 MB. |
| `surfaces.py` | What the browser has to know about a material, told by its name: how it shines, its fine surface, its one flat colour. |

From one machine to the next: everything the house is made from is in the repository, so the film file is made again in three minutes and never sent. The baked rooms take most of an hour; `./make.sh kit` puts them into `models/pub/raw/kit`, in pieces of 6.5 MB, small enough for any drive. `work.py` in the root of the repository carries that folder through Dropbox, and `./make.sh start` unpacks it when it is a new one. Without Dropbox: `./make.sh start <folder with the pieces>`; their names do not matter.

The browser version step by step (`make.sh walk` runs them in this order): `walk.py ways` finds the floor one can stand on, stops if a room cannot be reached, and sets out some eleven thousand eyes, where people stand and where the free camera can float. `eyes.py` draws the house from every eye on the graphics card, each face in a number of its own, and so knows in three minutes what can be seen. `ready` throws the rest away and closes the holes, `gravy` makes the light copy of him, `bake` puts the light into the pictures (`10 4` at the end for a draft in a few minutes), `develop` changes how bright a room is without baking again, `pack` writes the files, `simple` the simple house, `puppet` the pieces of Scrappy for both versions, `lamps` the light along his way, and `web.py` mends the rims of the baked patches and makes everything small. The page itself is four scripts in `../../models/pub/walk`: `pub.js` (the rooms, walking, the map), `full.js` (how both versions look), `shoot.js` (the camera), `scrappy.js` (the robot at work).

The house is built in three versions from the same scripts: film (`build.py` alone), `light` for baking, `simple` for the simple browser house. `kit.LIGHT` and `kit.SIMPLE` say which one is being made.

What we learned:

- **Even is what looks fake.** Straight walls, equal boards and tidy tables gave a dolls' house. One pass that leans the whole house, three kinds of burger on the plates and a wet mop did more than any material.
- **A thing needs a reason.** Every lead ends in a socket, every tap has a pipe, a gas bottle is chained to the wall.
- **Ask the file what touches nothing, and what is inside what.** By eye the rooms looked finished. The list named a radio floating in a doorway, a bell in front of its post, a coat growing through a chest of drawers and a robot arm up to the elbow in a boiler.
- **A clean chair is a new chair.** Seats are worn where one sits, floors where one walks, and only there.
- **Bake on the graphics card, denoise with the paint beside it.** Told which part of a picture is paint and which is light, the denoiser keeps the grain and takes only the noise.
- **Two things in one plane fight.** Plaster and brick at the same depth come out as jagged patches. One of them stands a few centimetres in front, always.
- **With few folds, cloth has one skin.** Two of them four millimetres apart came through each other on every bed. And cloths that lie on each other bend at the same places: quilt and blanket each with their own folds looked torn along the edge of the mattress.
- **For the browser, a wall ends where the room ends.** One long face behind two rooms gets the light of only one of them, a pale strip in the corner of the other. `plan.py` has the places where walls are cut.
- **Look at a corner from outside too.** The walls met along the inside corner, which left a notch outside, with the cream paint of the bar showing on the street. The front and back walls now go on round it (`corner=` in `kit.wall`).
- **Give what people come to see its own picture.** The shop front shared one baked picture with the whole street, and its gold letters came out grey and torn. With a picture to itself they are sharp.
- **Join before you unfold.** A turned bowl made of loose rings became a pile of slivers in the baked picture, black and striped. `joined_up()` in `walk.py` sews such pieces together first.
- **Bake nothing that lies in the dark.** A third of every baked picture went to undersides and backs that no light reaches. A quick first bake finds them, and they get a tenth of their size (`unlit()`).
- **Baked light is too dark along every seam.** Half of each dot there is measured inside the next thing. On white cloth that draws thin grey lines, so `web.py` paints the rim again from the inside. That also lets the patches lie close together, and everything got twice as sharp.
- **Cloth lies over a round seat.** Woven thread by thread to the middle, it looked like a wire model.
- **A copied Blender file loses its pictures.** Posters went missing in a whole set of stills. `light.pictures()` finds them again, and stops if one is really gone.
- **Draw no grain, cut it.** Wood grain painted onto beams looked like a computer game at any size. Cut two or three millimetres into the shape (`carve.py`), the light does the rest.
- **One piece, one colour.** Even with real cuts the wood was taken for a print as long as dark streaks were painted along them. Now a board has one tone of its own, the next board another, and everything that makes it wood is shape: few strokes, in groups, one board with many and the next with hardly any. The measure was the clay football match on the television, the smallest and plainest thing in the house and the first that everybody believed.
- **Bricks are laid, ropes are twisted.** A picture of bricks with a bit of relief is a print from every side. Single bricks, each with its own tilt, dent and missing corner, are not (`masonry.py`). The same goes for a rope: three strands round each other instead of a striped tube (`kit.rope`), two crooked turns and a loose end.
- **Use the thing itself.** A set made by hand borrows from the desk it was made on. A heat sink on the wall with two valves is a radiator and a joke at once, and nobody thinks of a computer picture. Each borrowed thing replaces one that was there and does its work: no more things than before.
- **Who lies on a cushion, lies in it.** Gravy's model rests on a few points, so on any cushion there was air under him. The cushion gives way instead: his underside is measured, the filling meets him everywhere and stays plump around him.
- **Old brick is loose brick.** The cellar read as a print while its bricks were as neat as new ones. Thicker joints set back a third of a brick, sizes and lean twice as wild, one in fifteen standing out, and the ends of bricks at the corners of a pillar: now somebody laid it.
- **The world outside is a backdrop.** Glass towers with printed windows gave the street away. Now they are painted card with the windows cut out and a torch inside, the sky is brushed on cloth, the clouds are cotton wool on fishing line and the moon is a button.
- **A tile is a small slab too.** Drawn grout lines are straight for ever. Tiles that were cut and laid one by one catch the light each in its own way, even where the pattern is only black and white.
- **A glass on a set is a thin shell.** Real glass with its thickness came out speckled, with a black foot. A clear skin with a bright edge, and cast resin for the beer, look like what a model maker would put there. Only the stem of a wine glass is real solid glass: it bends what is behind it, and without that nobody sees it. And a flat bottom needs a second edge just inside its rim, or the smooth shading turns the whole foot into a mirror.
- **Dirt in the corners also finds what stands on a table.** The dark that gathers in corners drew a black disc under every glass. Table tops have none.
- **A small set has a small focus.** Everything sharp from the nose to the back wall is what a game looks like. The lens counts the pub as a model at a sixth of its size (`lens.py`), and it reads as something on a table at once.
- **And not too wide a lens.** From a corner with 20 mm every room looked like a screenshot, however good the things in it were. Two steps back, 22 to 25 mm, the iris open to f/4 to f/7: the same room is a photograph of a set. Something blurred in front, a chair or a post, helps more than anything added to the room.
- **Round sticks are whittled.** Chair legs from a smooth tube were the last thing everybody took for a computer picture. Long flat knife cuts, each leaning its own way (`knife` in `kit.py`), and the hoop of the back goes into a hole in the seat.
- **Uneven boards need air under them.** The floor got boards that stand a few millimetres high or low, and the lowest of them sank under the mortar below: sandy patches with a torn edge, which looked like worn paint. What lies under a floor lies three centimetres deeper.
- **Four arms need a place to rest.** Hanging beside him they were one brown knot. What he does not need is behind his back, as with a waiter, and when the burger lands one hand goes up. Between any two arms one sees the room.
- **The first picture needs somebody in it.** Rooms alone, however good, were "a fine 3D scene". The same room from two steps back with Scrappy serving and Gravy asleep, both large and sharp, and the back room soft behind them, was believed to be a model on a table.
- **Every hand has one job a stranger can name.** One holds the rim of the plate it has just put down, one carries the empty plate from below on its palm, one waves, one waits behind his back. Two hands at the same thing are a knot.
- **Film grain is made, not left over.** The speckle that remains when a picture is not finished is coarse in the dark corners and looks like a fault. `lens.py` lets it differ from the clean picture by a sixth at most, and so it is as fine in the dark as in the light.
- **Clay strands need a low light from the side.** With a lamp from the front, Gravy was one orange shape. Two small cool lamps, one behind him and one from the side of the fire, and only a fifth of the fire's own orange: every strand has its little shadow, and he is the brown he was approved in (`his_light` in `canon.py`).
- **Worn paint chips as big as a rivet.** Larger ones are a pattern, smaller ones are dirt. And they sit at edges and where hands go.
- **One painted chair among seven.** Two orange figures in a room of warm wood run into each other. A chair in a faded blue between them does more than any lamp.
- **Press it with two fingers.** Bath, foam, footballers and brass pipes came out of the numbers too regular. `bench.kneaded` pushes what was just made a little out of shape, as somebody would who had it in their hands.
- **No patch thinner than a dot.** In the baked pictures a patch narrower than one dot shows the colour of its neighbour: pale slits along panels and chair legs. `wide_enough` in `walk.py` makes every patch at least 2.4 dots wide.
- **A coat in folds lies on itself.** Laid flat for the picture, the pleats of a gown cover each other and share dots. `apart` cuts off what overlaps and lays it beside.
- **Dim is not black.** What gets little light still gets seen. Only what stays black in 48 rays a dot gets a tenth of the dots; dim things get half.
- **Walls are cut where the ceiling is.** A square of wall that is half in the room and half in the dark above it draws a black line under the ceiling (`CUTS["z"]` in `plan.py`).
- **An axe does not make scales.** Long smooth waves along a beam looked poured; short hollow bites, one behind the other, looked like a fish. Old beams get long flat cuts, three to seven times as long as wide, in groups, with plain wood between them and two or three long cracks (`hewn` in `carve.grain`).
- **Paint comes off in chips.** A pale line along every edge is what a computer does. Chips sit in groups, where boots and hands come first, each with a thin dark rim, and long stretches of edge have none.
- **What moves carries its own pattern.** Stains, chips and prints were worked out from the place in the house, and in the film they slid over the robot as he rolled. Whatever is picked up or rolls takes them from itself (`carried()` in `stuff.py`).
- **Prints lie on the skin.** Worked out in the air, a fingerprint across a dent turns into rings like those of a tree. On curved clay they are measured along the surface (`skin_`).
- **The cleanest thing in front decides.** In a room full of worn wood, one spotless head and one smooth bun were enough to call it a computer picture. What stands nearest gets the most of the hand.
- **A floor of one stone is a computer's floor.** Every slab has its own colour and tilt, some lost a corner, the joints are filled by hand, and people wore a dark way from the door to the bar and the fire (`slabs` in `stuff.stone`).
- **Coloured clay goes pale in strong light.** Red and orange flames turned pink under the lamp that should make them glow. The lamp for the room points into the room; the flames get next to nothing and a little glow of their own.
- **Colours of clay are pressed and smeared, not airbrushed.** An even blend from yellow to red looked sprayed on. Real clay keeps its yellow rim, and a thumb drags the red a few millimetres into it: a soft edge, but a narrow and uneven one.
- **A picture on cloth is still a picture.** The rugs were a printed sheet with a bump, and looked it. Now every stitch is a small bulge of wool in one colour, and the picture only says which (`needlework` in `cellar.py`). The tartan blanket went the same way: knitted from thick yarn, with a cord round its edge.
- **White is a coat of paint, not a colour.** The white bedroom looked like a page from a catalogue until the furniture had brush strokes, wood at the worn corners, gaps that differ, and a few things in it from the desk. Sun on the floor did the rest.
- **What stands on a long thing goes with that thing.** The house sinks and leans at the end, every piece by the floor under it. A long table is stiff, so its glasses have to follow the table and not the floor (`LONG` in `settle.py`).
- **The simple house has few corners, so it needs more air.** What lies a finger's width in front of a wall comes through it once both bend. There the panels stand 2 cm further out, light strips hang free of the vault, and a dark sheet lies under the boards.
- **A lens is many pictures.** For a blur with the right shape the browser draws the room from a few hundred spots of the lens opening and adds them up. While the camera moves, a quick imitation is enough.
- **Put the shot into the picture.** Every snap carries its place, lens and focus in a text field of the file, so nobody has to note down where the camera stood.
- **Head and wheel turn together.** With his head turned to the table and his drum still facing the way he came from, he seemed to roll backwards. The eyes go first, the head follows by a little, and the whole drum turns before he sets off.
- **What moves in a baked room needs the film, not the picture.** The walls carry light that went through the camera's film already. Multiplying a robot's colours with that gave pink arms and glowing plates. `lamps` keeps the light as it was before the film, and the page develops him with the same film as Blender (a cube of 24 steps a side).
- **What shines is not baked.** Baked into the pictures, the mirrored lamps stood as gold blots on every chair leg and rope, wherever one looked from. Only the light is baked; the page does the shine, for the eye that looks.
- **Clear glass has no colour.** A faint white on every pane looked right on a window and turned a pint of bitter pink. Clear glass only mirrors; frosted glass and nets may be white.
- **What leans on a wall is fixed to the wall.** The house bends at the end, and things bend only as one piece. Tiles that belonged to the kitchen range sank into the wall behind it. Now they belong to the wall.
- **Photograph every wall straight on.** Faults at the ceiling or behind a door never showed in the pretty views. Fifty-eight plain pictures, one wall each, found a dozen in ten minutes.
