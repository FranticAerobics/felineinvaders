# The art director

Looks at everything we make to be looked at (3D pieces, illustrations, banners, cards, icons, videos) and says whether it can go. Twice: as a flat idea before anybody opens Blender, and as the finished thing next to what was asked for.

It is not a perfectionist. Around 80 out of 100 goes out. Around 50, where it starts to look like a parody, does not.

## The way a new piece goes

1. **Brief.** One short file in `briefs/`: where it goes, what it is for, what it is meant to look like, what real thing stands behind it, what was asked, what must be right. Copy an old one.
2. **Ideas.** Four or so flat pictures from an image generator, from words only. Cheap, a minute each.
3. **Pick.** `python3 desk.py pick a.jpg b.jpg c.jpg d.jpg --brief briefs/x.md` names the best one, what to keep and what to do better. None good enough: change the words, not the bar. The picked one goes to `blueprints/`.
4. **Build.** From the blueprint, by whoever builds: a Claude, a local model, a person.
5. **Look.** `python3 desk.py look front.png left.png right.png --brief briefs/x.md --model piece.npz` compares the result with the brief and the blueprint. *Let it go*, *one round* (at most three fixes, each naming the part, what it is, what to make it), or *stop* (back to the blueprint). There is one round, never two; after that the owner decides.

A place with many rooms goes in as many pictures (`look bar.png kitchen.png attic.png ...`). The first five share a sheet; every further one is shown large as well, four to a sheet, so that no room is judged by its stamp.

Without a brief: `python3 desk.py look picture.png --name "Taxi" --asked "what was asked for"`. A video goes in the same way.

A thing for a film, print or a game also needs close-ups: `--close close-1.png close-2.png`, two to six of the spots where parts meet (`../3D modelling/scripts/props/photos.py` takes them). They get a score of their own, and the lower one counts. `--no-close "why"` when there are none. For a thing that will be built in 3D, `pick --object` also measures whether the picked picture shows one whole thing on a plain ground.

## What it asks

Two questions first, after every single thing that is made:

1. **Does it look the way it was meant to?** A clay figure from a stop-motion film, a cute animal, a bit derpy: whatever `meant:` in the brief says.
2. **Does it resemble what it is supposed to be?** Somebody who was not told what it is has to name it. A landmark or a face that comes out wrong is a stop.

A no to one of them is a stop. Then deeper:

3. **How close is it to the real thing, seen through the hands that made it?** Not next to a photograph, but next to what somebody would make who loves the real thing and has only their hands, the material and its tools. `real:` says what stands behind the piece, `photos:` shows it.
4. **Does it make sense?** The right parts, the right number, in the right place. Five wheels, or a hand without an arm, are not style.
   **Nothing goes through anything else.** A cable through a plate, a hand through a body, a picture in a door frame: at least a round, however small, and a stop when it is seen at once. Never licence. A piece that has a check of its own (the pub: `check.py`, `fit.py`, `clip.py`) is measured clean first, then looked at.
5. Everything else is **poetic licence.** Nobody counts the windows of a cable car.
6. **Could an ordinary visitor say "an AI made this" and point at why?** Then it does not go out. A professional may be able to tell.
7. **Would people believe that hands made it?** Only when the brief says `hands: clay` or the like. Somebody who was told nothing says how it was made: by hand, in doubt, or a computer. "A computer" is a round. The director looks at every joint for a pose that was bent instead of made: strokes that stretch, twist or run together in a swirl.
8. **What is it for?** `for:` in the brief, or `--for`: on a web **page** simple and light is right, and more realism is never a reason for a round. A **film** that is rendered once, **print**, or a **game** is pushed further. On a page a live 3D piece has 10,000 points at most, a picture 1 MB, a video 8 MB.

The full text it goes by is `DIRECTOR.md`. Change that, then run the test.

## What nobody showed it

`python3 desk.py sweep` finds every graphic that came onto our sites since the last time (`sites.json` says where) and writes down only what is really off. Before the owner hears of a flag, look at the real page; `drop <number> "why"` takes a wrong one away.

| Command | |
|---|---|
| `flags` | what is flagged and waits for a word |
| `show <number>` | a flag made ready for the owner's page: two pictures, the spot to circle, the words |
| `told <number>` | the owner has heard of it: a week of quiet |
| `word <number> ok` or `redo`, `"why"` | the owner's word. It wins, and the director goes by it from then on |
| `test` | the owner's old calls, good pieces broken on purpose, and one-line pictures. It has to get them all right |

## The owner's page

`desk-page/index.html` shows each flag as a strip of film with the spot circled in red, one plain sentence, *What's going on?*, and two buttons: *Fine as it is* and *Redo it*. Below it, what went out. The file here is only the page. It lives as a private Claude artifact whose storage holds the pieces (`looks/<number>`) and the answers (`words/<number>`); its address is in `desk.json`, next to the verdicts, not in this repo.

- **A new flag.** `desk.py show <number>` cuts the pictures, finds the spot and writes the words, all into `desk/show/`. Look at them, say in plain words where a visitor meets the piece, upload the pictures to the page, put their addresses into `src`, and write the file as `looks/<number>`.
- **An answer.** Read `words`, pass each new one on with `desk.py word <number> ok|redo "why"`, and do what it says: *redo* goes the whole way again, from the blueprint. Then write one short sentence into `done` of `looks/<number>`; the piece moves down to what went out.
- **Changed the page?** Look at it in six widths, in light and dark, before it goes up.

## How it works

Three fresh Claudes on the normal subscription, nothing extra to pay, each looks twice: once without being told anything, once with the brief, the blueprint, the family and the owner's earlier calls. The middle score counts; when they do not agree whether it can go, two more look. They never know who made the piece. Needs Claude Code, and the Python kit of `../3D modelling` (`fetch-tools.sh`). Verdicts are kept in a private place, not here.
