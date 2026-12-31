# Feline Invaders

Where our 3D pieces and pictures are made, and the art director who looks at them.

- **This repository is public.** No names of people from our mail or meetings, no contact details, no keys, no internal business notes, no quotes from chats.
- **The tools are open, under Apache 2.0. The cats, the logos, the films and the games are ours.** Only what we are glad to give away goes in. Other people's work goes in only if its licence allows it, and then it gets a line in `NOTICE`.
- **Words: few and modest.** Say what is there, once. No slogans, nothing about selling, no jargon a film person would stumble over (the licence by name belongs in the texts for developers and in `llms.txt`).
- **How to use a thing goes into `docs/llms.txt`**, step by step, in the same job in which the thing is made or changed, and only after the steps were tried on a fresh copy of the repository. The page itself stays short.
- **Nothing new goes to Blender, and nothing new goes on a page, before the art director has seen it.** Flat ideas first, then the blueprint, then the build, then one look at the result: `Art director/README.md`.
- **Where it goes decides how far to push.** On a web page: simple, recognisable, light (a live 3D piece at most 10,000 points). Realism is for films, print and games.
- **A hard thing is built from clean parts** (`3D modelling/scripts/props/README.md`): one material a part, `check.py` without a fault, laid on its concept picture, and close-ups for the art director. A rough shape made by an AI is only there to measure from.
- One round of fixes, no endless loop. What the owner says beats the score: write it down with `desk.py word`.
- `docs/` is felineinvaders.com: a push to main puts it online (GitHub Pages serves that folder, and only from a folder of that name). The logo in it is made by `3D modelling/scripts/feline-invaders/make.sh page`; do not edit `logo.bin`, the still pictures or the icons by hand. The page says only what is true of the studio, and little of it.
- `3D modelling/README.md` has the tools and how each piece was built. `./fetch-tools.sh` sets a machine up. Big files (`tools/`, `.blend`, `.glb`, `raw/`) stay out of git.

## Before and after every job

The owner stops on one machine and carries on at another, at any time. Nothing may exist on one machine only.

| Lives in | What |
|---|---|
| Git, this repository | Code, scripts, texts, finished pictures: everything a thing is made from |
| Dropbox, `Feline Invaders` | What is big and cannot be made again quickly: baked rooms, film frames, Blender files made by hand. `big/<project>/` here, and the folders named in `work.py` |
| The private drive, `Concepts` | Concept art and other light things. `concepts/` here, not in git |

- **Before:** `python3 work.py start` (on a PC `python work.py start`). It brings the newest code and what Dropbox has brought, and says what is still on its way. Then list the drive's `Concepts` with the connector and download what is new or changed into `concepts/`; `concepts/.drive.json` keeps the id of each file, a new id means a new file. Then read where the work was left: the owner's private notes, and the README of the folder.
- **While working:** work here, never inside the Dropbox folder. A Blender file that no script makes goes into `big/`. A helper script goes into git.
- **After, without being asked:** 1. the README of each folder that changed says how the thing works now, and `docs/llms.txt` how to use it; 2. new concepts go up to the drive; 3. `python3 work.py finish`, then commit and push what it names, `big-files.txt` too, until it says that nothing is only here; 4. where the work was left, what is open and what the owner decided go into the owner's private notes, never into this public repository.
- One person works on `main`. When more people join, each job gets its own branch.
