# Textures from a short text

[Patina](https://github.com/Kim2091/patina-toolset) (Apache 2.0, free, no account) turns a short text into a surface: bricks, wood, cloth, metal, stone, clay. No image model: everything is worked out, so it can be changed, repeats without a seam and goes up to 8K. What is made with it is ours.

**When to take it:** a game, a 3D web page or a film set needs floors, walls, cloth or metal as picture files; or an old texture has to be made again, larger. **When not:** a surface that has to know the shape it lies on (worn edges, dirt in the corners) is better off with `../props/materials.py`.

```
../../fetch-tools.sh textures                                     # once per machine
./patina guide                                                    # one page: how to write a recipe. Read it first
./patina sheet clay_cobbles.pat -o out/clay_cobbles.png           # one picture with every map. Look at it after every change
./patina export clay_cobbles.pat --size 4096 -o out/clay_cobbles  # colour, height, normal, roughness, metal, shadow
./patina gui clay_cobbles.pat                                     # sliders and a light to move, in the browser
```

Into Blender: `into_blender.py`, its first lines say how. Ready materials to start from: `../../tools/patina/src/presets/`.

`clay_cobbles.pat` is an example of our own: stones pressed out of clay, with the marks of a thumb. How it looks in Blender: `clay_cobbles.jpg`.

Saved for the next project that needs it; nothing on our pages or in our films uses it yet.

Learned: the number that `cells()` gives for a piece lies between 0 and 1, so make it whole before `rnd()`, or every piece gets the same one. Do not name a value `round`, `s`, or like a tool.

On Windows and Linux Patina runs by itself (`uv sync`, then `uv run patina`); its props in Blender (`.asset`) are for Linux only. A shape written as `.py` is a program: never run one from somebody we do not know.
