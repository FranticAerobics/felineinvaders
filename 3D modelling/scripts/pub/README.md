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
./make.sh walk                          # the browser version. About an hour; half of it once the last house is known
./make.sh look                          # photographs it: every room, six window widths; `look spots` goes to random places
./make.sh kit                           # packs it for the other machines; `walk` does that by itself
./make.sh serve                         # look at it on http://localhost:8000
```

It needs Gravy's lying figure (`../gravy/make.sh actor lying`, ten minutes and up to 25 GB of memory), the brass telescope (`../props`) and the old typefaces that `../../fetch-tools.sh` brings. `start` sees to all of it.

| File | What |
|---|---|
| `plan.py` | Every measurement of the house. Change a number here and all of it moves along. |
| `shell.py`, `street.py` | The building without its furniture, and London around it. |
| `bar.py`, `kitchen.py`, `cellar.py`, `rooms.py`, `attic.py` | What belongs to each room. |
| `things.py`, `canon.py`, `lived.py` | Things that stand in more than one room; things taken from the pictures of the deck; what people leave lying about. |
| `kit.py`, `stuff.py` | How to make a board, a turned leg, a pipe, a letter; and 40-odd materials, worked out from the place in metres, without a single photograph. |
| `settle.py` | Three hundred years on wet ground: at the end the whole house sinks and leans by two or three centimetres, and everything in it goes along. Just before that, `hold` moves what hangs or stands loose until it touches what carries it. |
| `light.py`, `cameras.py`, `shoot.py` | The time of day, where the camera stands, the pictures. |
| `pictures.py` | Everything flat. The dates on the posters are true; the history of the house before 2014 is made up. |
| `maps.py` | Puts the names on the plans. |
| `check.py`, `known.txt` | Finds what floats and what runs into something. The list holds the pairs that were looked at and are right, such as a bulb in its globe; `./make.sh check --keep` writes it anew. |
| `carry.py` | Moving to another machine: the kit, and the note of which house a file was made from, so that nobody works on an old one. |
| `look.py` | Walks through the browser version and photographs it. |
| `walk.py`, `web.py` | The browser version: where one can walk, what can be seen from there (the rest is thrown away), the light baked into one or two pictures a room, twelve bytes a corner. |

From one machine to the next: everything the house is made from is in the repository, so the film file is made again in a minute and never sent. The baked rooms and the list of what a visitor can see take over an hour; `./make.sh kit` puts them into `models/pub/raw/kit`, in pieces of 6.5 MB, small enough for any drive. `work.py` in the root of the repository carries that folder through Dropbox, and `./make.sh start` unpacks it when it is a new one. Without Dropbox: `./make.sh start <folder with the pieces>`; their names do not matter.

The browser version step by step, all in `walk.py` (`make.sh walk` runs them in this order): `ways` finds the floor one can stand on, `see` looks from all over it at every face of the house, `again` looks once more at the small ones it missed next to those it saw (the corner of a note, the hem of a shirt). Both skip what the last house already told them (`known.npz`) and look only at what changed and what stands around it. `ready` throws away what nobody can see and closes the holes, `gravy` makes the light copy of him, `bake` puts the light into the pictures (add `less=4` for a quick draft), `develop` changes how bright a room is without baking again, `pack` writes the files, and `web.py` mends the rims of the baked patches and makes everything small.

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
- **Baked light is too dark along every seam.** Half of each dot there is measured inside the next thing. On white cloth that draws thin grey lines, so `web.py` paints the rim again from the inside. That also lets the patches lie close together, and everything got twice as sharp.
- **Cloth lies over a round seat.** Woven thread by thread to the middle, it looked like a wire model.
- **A copied Blender file loses its pictures.** Posters went missing in a whole set of stills. `light.pictures()` finds them again, and stops if one is really gone.
