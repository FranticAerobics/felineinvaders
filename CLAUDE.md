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
- **Any machine has to be able to carry on.** What a thing is made from goes into git, the helper scripts too, never only into a scratch folder. What takes long to make again travels as a kit of small pieces on the owner's private drive: for the pub `make.sh kit` packs it and `make.sh start <folder>` puts it back. Pack it anew whenever the browser version was made anew.
