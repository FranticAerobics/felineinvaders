# 3D modelling

Free, open-source kit for turning flat artwork into 3D with Blender, plus the first model built with it: the SREday sticker.

## Start

```
./fetch-tools.sh                                   # once per machine; safe to run again
tools/venv/bin/python scripts/trace_logo.py sreday-puffy        # picture -> outlines and shape maps (or: sreday)
/Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/build_sreday.py -- sreday-puffy   # -> 3D model + render
```

On Windows (`fetch-tools.sh` is for the Mac): Blender from `winget install BlenderFoundation.Blender`, `potrace.exe` unzipped anywhere under `tools/potrace/`, the two studio HDRIs in `tools/hdri/`, and a venv in `tools/venv` with Pillow, NumPy and OpenCV. The commands are the same with `tools/venv/Scripts/python.exe` and `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"`. The scripts pick the graphics card by themselves (OptiX, Metal or CUDA).

Open `models/sreday/sreday.blend` in Blender to look around and tweak by hand.

A logo of your own (one shape with white lettering, clear background) goes the same way, nothing to edit; for coloured lettering on a dark shape add `--ink`:

```
tools/venv/bin/python scripts/trace_logo.py my-logo.png
/Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/build_sreday.py -- my-logo      # -> models/my-logo/
```

## What is here

| Path | What |
|---|---|
| `reference/sreday-logo-flat.webp` | The pixel-perfect logo. The shapes and colours come from this file only. |
| `reference/sreday-logo-3d-target*` | The look to reach: puffy pillow, round white tubes. |
| `scripts/trace_logo.py` | Traces the sticker outline and the white lines, and reads the gradient colours off the logo. |
| `scripts/build_sreday.py` | Builds the solid model, lights it, renders it. The numbers at the top set thickness and line height. |
| `scripts/picture_to_shape.py` | A flat picture becomes a rough solid shape (TripoSG, on this machine). |
| `scripts/build_liberty.py` | Builds the Statue of Liberty of the New York event header: three rough shapes joined into one, the hard parts from numbers, then cut down to web size with the light baked in. |
| `scripts/feline-invaders/` | The studio's own logo, from the flat sheet to a solid thing: one heavy version for pictures and films, one light version for the page. `make.sh` runs it all. |
| `scripts/gravy/` | Gravy the capybara, a film character in clay: the body from numbers, a coat of 7,000 strokes and 10,000 cuts, a nose and legs rubbed smooth, bones, a face that moves, and three finished sets to put him in. `make.sh` runs it all. |
| `scripts/props/` | Hard things, built part by part: clean parts, materials that wear, a check for holes, gaps and loose ends, close-ups, and a comparison with the concept picture. The first one is a brass telescope. Its own README has the steps. |
| `scripts/shot.py` | Photographs a page with the Chrome on the machine: any window size, phone or computer. |
| `scripts/city_file.py` | Looks into the file of six pieces a city has on the event pages, and swaps one piece in it. |
| `models/sreday/` | Outlines (`.svg`), gradient, the latest `render.png` (clear background), `angles/` and the angles PDF. The `.blend` and `.glb` are rebuilt by the script (not committed, 30 to 60 MB each). |
| `tools/` | Everything `fetch-tools.sh` downloads. Not committed. |

## The kit

All free, no account needed.

| Tool | For | Licence |
|---|---|---|
| Blender 5.3 | modelling and rendering | GPL |
| potrace | bitmap to vector | GPL |
| Inkscape | cleaning vectors by hand | GPL |
| Blender extensions: LoopTools, Bool Tool, Booltron, Extra Curve Objects, Extra Mesh Objects, Curve Tools, Simplify Curves+, F2, Edit Mesh Tools, Material Utilities, ambientCG Material Importer, Enhanced SVG, Export Curve as SVG, 3D Print Toolbox, Tissue | modelling helpers | GPL |
| Built in, switched on: SVG import, Node Wrangler | | GPL |
| mcp-for-blender (`tools/addons`) | lets Claude drive an open Blender window | GPL |
| Poly Haven add-on (`tools/addons`) | asset browser | GPL |
| 4 Poly Haven studio HDRIs, 2K | lighting | CC0 |
| 3 ambientCG materials (2 plastic, 1 rubber), 2K | surfaces | CC0 |
| TripoSG (`./fetch-tools.sh shapes`, 8 GB, only where it is needed) | a picture becomes a 3D shape | MIT |
| Python: Pillow, NumPy, OpenCV, scikit-image, Shapely, svgpathtools, trimesh, fontTools | tracing and mesh work | BSD / MIT / Apache |

Left out on purpose: BlenderKit (its library needs a sign-in) and Sverchok (700 MB, no job for it yet).

## Two versions of the sticker

| Name | Built from | Outline |
|---|---|---|
| `sreday` | the flat pixel-perfect logo | the logo's own outline |
| `sreday-puffy` | the same flat logo, so the front matches the real sticker; thick soft-touch pillow (matte, 20% of the light passes through), smooth back, chrome lettering standing tall on the flat top (it never bends over the shoulder), cut from the traced outline with a rounded top edge; the ceiling light and a white tent round the sides fall on the metal only | the logo's own outline, a little wider all round, the notches between its lobes rounded and its waves ironed flat (`iron` in `trace_logo.py`) |
| `llmday-puffy` | the LLMday logo by the same rules as `sreday-puffy`: soft-touch black pillow, solid (no see-through, firmer on the dark grey), lettering in chrome of the logo's own green (a softer mirror than SREday's, the letters being wide flat faces), rim lights in that green | the logo's own outline, a little wider all round, ironed |
| `platformday-puffy` | the PLATFORMday logo, same recipe as `llmday-puffy`: soft-touch black pillow, chrome lettering and rim lights in the logo's own amber | the logo's own outline, a little wider all round, ironed |
| `sreday-from-picture` | the 3D target picture: its lettering, tube width and colours (kept for reference) | scalloped: the lettering plus an even margin |

Angles and PDF for either: `Blender -b models/<name>/<name>.blend --python scripts/render_angles.py`, then `tools/venv/bin/python scripts/angles_pdf.py <name>`. The angle pictures have a clear background with a soft shadow; the PDF and the contact sheet lay them on white.

## A piece for an event header

The Statue of Liberty is the example. First the art director (`../Art director/README.md`): ideas, one blueprint. Then:

```
./fetch-tools.sh shapes                                                        # once
P="../Art director/blueprints/statue-of-liberty.jpg"; R=models/statue-of-liberty/raw
tools/triposg/venv/bin/python scripts/picture_to_shape.py "$P" $R/whole.obj --seed 1
tools/triposg/venv/bin/python scripts/picture_to_shape.py "$P" $R/head.obj --seed 2 --fine 8 --box 590,100,800,330     # a face needs its own run
tools/triposg/venv/bin/python scripts/picture_to_shape.py "$P" $R/hand.obj --seed 2 --fine 8 --box 545,30,640,215
Blender -b --factory-startup --python scripts/build_liberty.py -- figure parts finish
tools/venv/bin/python scripts/city_file.py put <site>/home/assets/stage/city/nyc/nyc.bin models/statue-of-liberty/liberty.npz new.bin
```

A piece has 10,000 points at most and stands in the same light as the others; at the size it has on a page 7,000 faces look the same as 50,000. The page also needs a still of it (480 x 480 `.webp`, clear background), taken with the site's own `stage3d.js` in each brand's light, because phones only ever see that.

## The Feline Invaders logo

```
cd scripts/feline-invaders
./make.sh page      # half a minute: docs/logo.bin, the still pictures, the icons and the card of felineinvaders.com
./make.sh film      # ten minutes, 600 MB: 12 million points and five pictures of 2000 x 2000
```

1. `trace.py` reads every colour island of `reference/feline-invaders-logo-sheet.webp` as a smooth outline. `layers.py` adds what the flat drawing hides: the disc goes on behind the letters, so do the beam and both cats, all the way down, because a cat that jumps shows what is under it. It also takes the black apart: each cat gets its own even outline, and the black behind it stays with the disc.
2. `volumes.py` blows each piece up like a cushion. Seen straight on, every piece still ends exactly where the drawing says.
3. `page.py` makes the same bodies again with 39,000 points instead of 12 million: rows of points along every outline, and between them only where the surface bends. `bake.py` measures how much light reaches every point, `pack.py` puts it all into one file.
4. `render.py` lights it in Blender with the studio from `light.py`. The page has the same studio in its shader (`docs/logo.js`), so both look alike.

What we learned about making it move (`docs/page.js`) and keeping its edges calm (`docs/logo.js`):

- **A feeler is a ball on a springy stem.** It has no movement of its own. The head speeds up, the ball lags behind, the stem bends into an arc and pulls back harder the further it goes. Jump, turn and nod all feed the same spring, so everything fits together.
- **A small thing on a curved face needs its own floor.** The rim of an eye or a nose is laid at a fixed height above the face under it. Solving the height right at the edge gives saw teeth.
- **The black behind is not the black around.** In a flat drawing the outline of a figure and the dark background run into one. The moment the figure moves, or stands alone somewhere else, a lump of background comes along. So every figure gets its own even line all the way round, also where the drawing does not show it.
- **Bake the shade per group.** What moves as one piece gets its shade measured alone, or it carries the shadow of its neighbour with it when it leaves.
- **Edges.** The canvas has exactly the pixels of the screen and sits exactly on them. The logo is drawn up to twice that size, every pixel looked at in four places, then brought down and averaged as light, not as numbers. A mirrored lamp is never drawn sharper than one pixel can show. A slow machine gets a smaller drawing by itself.
- **Look at it from everywhere before it goes out:** twenty angles, every movement at its furthest, and a film through the hardest moments for the art director.

The light version is over the 10,000 points a piece on a page may have. It is the whole page there, not a decoration on one, and weighs less than a photograph.

## Gravy the capybara

```
cd scripts/gravy
./make.sh quick     # a few minutes: a rough one, to see what a changed number does
./make.sh actor     # ten minutes, 25 GB of memory at the most: the real one, models/gravy/gravy.blend
./make.sh frames    # after actor, ten minutes: him at the bar, on a wet street, at the market
./make.sh page      # after frames, under an hour: poses, a six second clip, him from 72 sides, and a page with all of it
```

He is a clay figure, the way his pictures show him, and so is everything around him.

To put him in a scene of your own: append the collection "Gravy" from `gravy.blend`, or open the file and build around him. `poses.py` holds the poses and small words to move him with: `turn("head", z=20)`, `eyes(up, side)`, `face(blink_left=.5, wide=.3, sniff=1)`, `chew(t)`, `walk(t)`, and `spark()`, which puts a light in his eyes where the lens sees it. `stage.py` shows how a finished frame is put together, `clip.py` how he moves through time.

1. `head.py` takes the form of his head out of his own pictures: TripoSG makes rough heads of three of them, and the script lays them over each other and averages them. `likeness/` then measures seven of his pictures: where the camera stood, his outline, which way the strokes run, which lamps were on, and the colour of the clay under those lamps. What comes out is kept in `head.npz`, `outline.npz` and `coat.npz`, so these steps only run again when the pictures change.
2. `form.py` is the body without its coat. Every part is a rule for how far a point lies from the surface, and the parts are blended softly. Nose, lips, lids, ears and feet are modelled on the head here. The table `ODD` makes his two sides different.
3. `fur.py` lays about 7,000 strokes of clay on it, melted into the body and into each other, and then presses about 10,000 cuts between them, on the body never two side by side. Towards the nose, the lids and the feet all of it gets shorter, flatter and less, and the last strokes run out into the smooth clay. It ends halfway down the lower legs, on each leg at another height.
4. `thin.py` brings the skin down to 2.8 million triangles, `paint.py` colours it, point by point and stroke by stroke, and says how much of every point was rubbed smooth.
5. `face.py` works out the moves of the face: lids that slide round the eyeball, brows, a smile on each side, a sniff, the upper lip, breath, and what the jaw takes along.
6. `rig.py` gives him bones, teeth and a tongue, `actor.py` the surface, the eyes and the studio, and saves him. It is one clay, and what hands did to it: cut with a tool and left dull on the coat, rubbed with a thumb until it shone on the nose, stroked lengthwise on the legs, smoothed on the lids and the ears.
7. `stage.py` is the sets: a bar, a street, a market, a burger, a snail, all made there. Nothing is downloaded.
8. `clip.py` moves him through six seconds, twelve pictures a second, each shown twice, as clay is filmed. `turntable.py` photographs him from 72 sides, `pack.py` makes it all light enough for a page.

To measure his likeness again: `likeness/likeness.sh read` (twenty minutes and more; the colours come out a little rougher than the ones kept here, which were evened out afterwards). `likeness/likeness.sh compare` puts the finished model behind his own cameras and says how far apart the colours are.

What we learned:

- **The bare body first, from every side.** A coat hides a wrong shape only until he turns.
- **Lay his picture next to the render at the same angle.** Alone, a face looks fine. Side by side one sees at once that the head is too narrow and the mouth too short.
- **Lay outline over outline.** Matched at the eye and the nostril, his picture showed what nobody saw side by side: the bridge of the nose was too low and the front too pointed.
- **Ask the pictures, not the eye.** Points on his face, marked in seven pictures, give the seven cameras. Through the same camera his picture and the model can be laid on each other to the pixel: that is how the head got his outline and the clay his colours.
- **Measure the finished thing.** The outline fitted well on the bare head, two pixels off, and after nose, lip and lids it was eight again, always to the inside: the bridge of the nose had lost its arch and ended in a point. `likeness/refine.py` measures the head as it leaves `form.py`, and gives back what is missing.
- **Take the lamps away first.** A colour picked from a picture is clay and light together. Rendered with one lamp at a time, the model tells which lamps the picture had, and what is left is the clay.
- **Seven pictures laid over each other blur an edge.** Where slate meets rust the average looks sprayed. On each picture alone the edge is torn, stroke by stroke, in colour and in light and dark. It runs where the last strokes are, so the coat and the colour have to end in the same place.
- **The way he holds his head belongs to the likeness.** It is carried high on a long neck, the nose tipped a little down.
- **The face is in the folds.** One groove, two lobes of the lip, a pad for the nose, a crease over the lid: without them a muzzle is a balloon.
- **Look at crops, next to his.** The numbers said the lids were right. Cut out of both pictures and enlarged, his lid is a roll of the same rust under a brow of clay, with a thin lower lid and a hollow below it, and the strokes come right up to it. Mine was a pale ball in a bald ring.
- **An average is not a picture.** The slate had the right colour on average and still looked like felt: his is darker and shines, so its dark parts are darker and its light parts lighter. Look at the spread as well as at the middle.
- **A nostril is more than a hole.** Black holes on a smooth nose look punched. His lie in a hollow that takes the light away from above, with a worn, paler fold standing under them.
- **Fur made of clay is laid on and cut in.** Strokes alone look like leaves or scales, grooves alone look like bark. Rounded strokes that melt into each other, with deep cuts pressed along their sides, look like a coat. On the body the strokes hardly stand out: it is one mass, and single cuts, thin at the top and blunt at the end, make it hair. Two cuts side by side leave a sliver with rings on it, like a finger, so `apart()` keeps only one of them. On the head the cuts have to be long, thin and shallow, on both sides of every stroke. Short ones look like holes poked in a ball.
- **Nothing finer than the grid.** A cut thinner than one step of the grid comes out as a row of stitches. The field is smoothed by less than a step before the skin is taken from it, and ripples as short as a triangle are ironed out of the skin afterwards.
- **One clay, several hands.** What tells nose from coat is less the colour than what was done to the clay: closed grain, the way the thumb went, a soft shine.
- **An edge between coat and skin looks like clothing.** Length, height, number and colour each fade out over their own distance. On the legs the edge sits below the belly, single strokes run on into the dark clay, and some rust is rubbed into it: as high as the belly it is a boot.
- **What is uneven makes him someone.** One lid hangs lower, one ear turns outwards, the nostrils do not match, the mouth is a little off.
- **Spread a movement by distance, not by triangles.** Where the triangles are uneven, a jaw that was smoothed from point to point opens in steps, like a staircase.
- **Mind the film look.** The renderer's own film look bleached the rust to orange. With the plain one the colours stay what they were mixed to be.
- **A clay figure needs a clay world.** On photographed stones he looks pasted in.
- **Give him something small to do.** A snail in his way says more about him than a pose.

## Turnable viewer

`viewer/index.html` is the page that shows the model turning (three.js, loaded from a CDN). It loads `sticker.glb` from its own folder: copy `models/<name>/<name>-web.glb` next to it under that name, together with the render pictures the page lists, and serve the folder.
