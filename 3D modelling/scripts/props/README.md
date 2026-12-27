# Props

Hard things for films and games (a telescope, a crate, a lantern), built part by part.

```
B=/Applications/Blender.app/Contents/MacOS/Blender; PY=../../tools/venv/bin/python; OUT=../../models/telescope
$PY match.py concept $OUT/concept.webp                                       # 1. is this a picture one can build from?
$B -b --factory-startup --python telescope.py -- $OUT/telescope.blend        # 2. build it; check.py runs at the end
$B -b $OUT/telescope.blend --python photos.py -- $OUT/raw 1000 64            # 3. front, two sides, close-ups
$PY match.py outline $OUT/concept.webp $OUT/raw/front.png $OUT/raw/match.jpg # 4. lay it on the picture
cd "../../../Art director"; R="../3D modelling/models/telescope/raw"
python3 desk.py look "$R"/{front,side-1,side-2}.png --brief briefs/telescope.md --close "$R"/close-*.png    # 5. the art director
```

| File | What |
|---|---|
| `match.py` | Measures pictures: one whole thing on a plain ground? How well does the model cover the concept, and where not? Also compares with a rough shape from `picture_to_shape.py`. |
| `parts.py` | Closed, clean parts: turned on a lathe, rods and straps, blocks, screws. |
| `materials.py` | Brass, copper, steel, iron, wood, leather, rubber, paint, glass, clay. Worn on the edges, dark in the corners, on any shape, without painting. |
| `check.py` | Looks for holes, loose pieces, parts turned inside out, buried or floating parts, more than one material on a part, and ends that lead nowhere. `check.py -- test` breaks a stool in ten ways and has to notice each. |
| `photos.py` | The pictures for the art director. It finds the busy spots by itself; `scene["close"]` names those that always have to be seen. |
| `telescope.py` | The first thing built this way. 67 parts, about 470,000 triangles. |

What we learned:

- **One picture for one thing.** Plain ground, seen a little from the side, nothing cut off. A person's drawing is best.
- **A rough shape made by an AI is a ruler, not a start.** Up close it is one melted lump. Measure from it, build your own, put it away.
- **From far is not from near.** The telescope got 83 as a whole and 74 for its close-ups. The lower one counts.
- **A hair of a gap is a gap.** `check.py` found hinges that ended just short of their slats. Nobody had seen it on the pictures.
- **Choose what has to be seen before the first look.** Picked anew each time, the close-ups left out the lens just after it had been called bad.
- **No dents in glass.** What makes brass look handmade makes a lens look like foil.
- **Wood sawn across is dull and dark.** With the same shine as the sides it looks like stone.
