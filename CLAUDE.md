# Feline Invaders

Where our 3D pieces and pictures are made, and the art director who looks at them.

- **This repository is public.** No names of people from our mail or meetings, no contact details, no keys, no internal business notes, no quotes from chats.
- **The tools are open, under Apache 2.0. The art is ours** (`MANIFESTO.md`, `LICENSE-ART.md`). What goes in: tools, techniques, game logic, example pieces we are glad to give away. A picture or model of our characters or of a logo gets its line in `LICENSE-ART.md` in the same commit. Film and game art, masters and drafts stay out. Other people's work goes in only if its licence allows it, and then it gets a line in `NOTICE`; sound effects, music and voices from ElevenLabs never go in.
- **Words: few and modest.** Say what is there, once. No slogans, nothing about selling, no jargon a film person would stumble over (the licence by name belongs in the texts for developers and in `llms.txt`).
- **How to use a thing goes into `docs/llms.txt`**, step by step, in the same job in which the thing is made or changed, and only after the steps were tried on a fresh copy of the repository. The page itself stays short.
- **Nothing new goes to Blender, and nothing new goes on a page, before the art director has seen it.** Flat ideas first, then the blueprint, then the build, then one look at the result: `Art director/README.md`.
- **Where it goes decides how far to push.** On a web page: simple, recognisable, light (a live 3D piece at most 10,000 points). Realism is for films, print and games.
- One round of fixes, no endless loop. What the owner says beats the score: write it down with `desk.py word`.
- `docs/` is felineinvaders.com: a push to main puts it online (GitHub Pages serves that folder, and only from a folder of that name). The logo in it is made by `3D modelling/scripts/feline-invaders/make.sh page`; do not edit `logo.bin`, the still pictures or the icons by hand. The page says only what is true of the studio, and little of it.
- `3D modelling/README.md` has the tools and how each piece was built. `./fetch-tools.sh` sets a machine up. Big files (`tools/`, `.blend`, `.glb`, `raw/`) stay out of git.
