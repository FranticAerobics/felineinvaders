# The engine

The start of our own engine for small 3D games in the browser. Today a cat walks and jogs on a floor, slides along crates instead of walking through them, and a camera follows him. It is a trial, not a game: no sound, no goal, no enemies.

Everything that decides is written in [Blood](https://github.com/anomalyco/blood) (MIT), a new language that becomes a small WebAssembly program. The page hands it the player's wishes and draws the numbers that come back.

```
./make.sh setup    # once per machine: Blood 0.0.30, and LLVM for WebAssembly on a Mac
./make.sh build    # checks the code, runs its tests, makes web/feline.wasm
./make.sh play     # http://localhost:4180/engine/web/   arrows walk, Shift runs, drag to look; on a phone the thumbs
./make.sh look     # measures it, and photographs the page at six widths into out/
```

| Here | What it is |
|---|---|
| `game/world.blood` | Walking, bumping into crates. No file, no screen: all of it can be tested |
| `game/game.blood` | The character and his moves, how one blends into the next, the camera |
| `game/page.blood` | The few calls the page may make |
| `model/` | Reads a `.glb` and poses its bones. Taken unchanged from [Bloodlathe](https://github.com/Sstobo/bloodlathe) (MIT), commit `34feecd` |
| `web/` | The page: `feline.js` talks to the program, `draw.js` draws with WebGL 2. `feline.wasm` is in git, so that the page runs without the language |

The cat comes from `../big/characters/lime-cat`, which `work.py` brings. Any other character of Bloodlathe: `./make.sh play ../big/characters/NAME/NAME.glb`.

## Is Blood the right language for it?

Yes for the part that thinks: rules, movement, bodies, sound later. Measured on 1 January 2027 on a MacBook with an M5 Max, with the lime cat (75 bones, 32,900 triangles):

| | Ours | three.js, the usual way |
|---|---|---|
| Moving the bones of 100 walking cats | 0.33 ms | 1.30 ms |
| What a visitor downloads, zipped, without the cat | 94 KB | 164 KB before a line of the game |

One whole frame of the game takes 0.009 ms, and 0.5 ms together with handing it to the graphics chip; there are 16 ms for it. three.js can do far more than these few files, so the sizes will come closer as ours grows.

No for the rest: Blender only speaks Python, and the website and the slides are ordinary pages. They stay as they are.

What to know before building on it:

- **It is three weeks old and calls itself pre-alpha.** It changes almost daily and promises nothing before 1.0. So the version is pinned in `make.sh` and goes up only on purpose: change the number and the sums, `./make.sh build`, read its `UPGRADE.md`. The part from Bloodlathe was written for 0.0.25 and ran on 0.0.30 without a change.
- **No 3D engine comes with it.** Maths, sound, shaders and pictures do. Drawing is ours, in `draw.js`. Nobody else's engine in Blood was old or tested enough to build on.
- **Not tried yet:** a real phone, Windows, sound, more than one character on the screen.
- Keep the rules in Blood and the drawing in the page. If the language ever goes away, the page, the characters and the tests' ideas stay, and only `game/` is written again.

## Learned

- How fast somebody walks is read from his own feet when his file is opened (`pace`). With guessed speeds the standing foot slid 46 cm in every metre of walking and 30 of jogging; now 15 and 5. The rest is in the recorded moves.
- Short legs step quicker, by the square root of their length. Otherwise a cat with legs of 28 cm walks 30 cm a second, and nobody has the patience.
- Whoever runs into a crate has to lose his speed, or he runs on the spot.
- Use only the first smaller copy of his painted skin (`TEXTURE_MAX_LOD`): the next ones run together across the seams and show as cracks.
- In Blood, a call from the page keeps its game in `std.hot` and takes it out and puts it back (`try_box_take`, `try_box_put`); inside `try_with_box_mut` it may not write into the page's memory.
