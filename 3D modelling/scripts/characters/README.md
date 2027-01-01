# A walking character from drawings

[Bloodlathe](https://github.com/Sstobo/bloodlathe) (MIT, free, no account) carves a 3D character out of drawings that show it from eight sides, paints it, gives it bones and recorded moves (by Quaternius, CC0) and writes one `.glb` for a game or for Blender. No graphics card needed. The drawings come from any image maker that takes a picture as a reference; that part uses up the plan you have there.

**When to take it:** a character for a game, seen small or from some way off; somebody in the background; a quick look at whether a design works once it moves. **When not:** a hero seen from near, or anybody in a film. Those are built by hand in clay, like [Gravy](../gravy).

One character was made with it so far, a cat on two legs with a big head, in about half an hour. He is known at once and his feet do not slide. From near his colour is patchy, his hands are lumpy and his cheek tufts melt together: 50 of 100 from the art director, 68 from far away. So nothing on our pages uses it yet.

```
../../fetch-tools.sh characters                      # once per machine, about 700 MB
./bloodlathe questions person > questions.json       # about your picture; write the answers to answers.json
./bloodlathe start NAME picture.png "who it is, in one line" answers.json
./bloodlathe orders NAME                             # the words for each drawing, and which pictures go with it
./bloodlathe build NAME                              # one to four minutes
```

Each drawing is saved as `big/characters/NAME/source/SHEET.png`; everything that belongs to a character lives in `big/characters/NAME`, which `work.py` carries to the other machines. Keep the finished `.glb` there too. The build leaves it in `../../tools/bloodlathe/src/out/figure/NAME/NAME.glb` and shows it at http://localhost:4170, where a small server goes on running until you stop it. All commands: `../../tools/bloodlathe/src/AGENTS.md`. An example with everything in it is `big/characters/lime-cat`, where Dropbox has brought it.

Then, in this folder:

```
../../tools/venv/bin/python sway.py IN.glb OUT.glb                          # tail and antenna swing in every move
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P film.py -- OUT.glb FOLDER still             # pictures for the art director; also: close, or nothing for ten seconds of film
```

Learned on the cat:

- The tool expects human proportions. `big-heads.patch`, which `fetch-tools.sh` puts on top, lets it look for a head up to half as tall as the body, and stops it from taking the tip of an ear for a hand.
- Turn the drawings down when they are wrong, before the build. The colour drifts from sheet to sheet: set it back to the exact one. Eyes and dark marks that also show in the side views come out twice: paint them over there and keep them in the front view.
- A tail or an antenna is left out of the drawings and added in `gear.json` as a `tube` with bones.
- Eyes without a pupil are drawn on the face: `"magenta": false` and `"spin": "--no-eyes"` under `sheets` in `brief.json`. If the three-quarter views of the head are turned too little, add `--straight --unturned`.
- Paws like mittens come out better from the drawing of the body than from a drawing of the hand.
- A limping walk means uneven joints: give both sides the same numbers in `joints.json`.
- Look at the shape in one plain colour before anything moves. Patches and lumps show up at once there.

It is young and changes fast, so the version is pinned. On a PC it runs inside Ubuntu (WSL); we tried it on a Mac only.
