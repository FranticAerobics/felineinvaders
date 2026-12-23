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

## What is here

| Path | What |
|---|---|
| `reference/sreday-logo-flat.webp` | The pixel-perfect logo. The shapes and colours come from this file only. |
| `reference/sreday-logo-3d-target*` | The look to reach: puffy pillow, round white tubes. |
| `scripts/trace_logo.py` | Traces the sticker outline and the white lines, and reads the gradient colours off the logo. |
| `scripts/build_sreday.py` | Builds the solid model, lights it, renders it. The numbers at the top set thickness and line height. |
| `scripts/picture_to_shape.py` | A flat picture becomes a rough solid shape (TripoSG, on this machine). |
| `scripts/build_liberty.py` | Builds the Statue of Liberty of the New York event header: three rough shapes joined into one, the hard parts from numbers, then cut down to web size with the light baked in. |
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

## Turnable viewer

`viewer/index.html` is the page that shows the model turning (three.js, loaded from a CDN). It loads `sticker.glb` from its own folder: copy `models/<name>/<name>-web.glb` next to it under that name, together with the render pictures the page lists, and serve the folder.
