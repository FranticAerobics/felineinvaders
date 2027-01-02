#!/usr/bin/env python3
"""The art director's desk. Every new picture passes here before it is built, and again before it goes on a page.

  desk.py pick  <idea pictures...> --brief briefs/x.md      several flat ideas: which one becomes the blueprint (--object: can one build from it?)
  desk.py look  <picture or video> [other sides...] --brief briefs/x.md [--stage idea|build|page] [--builder claude|local|hand]
  desk.py look  <picture or video> --name "Taxi" --asked "what was asked for"      without a brief file (--light: the page is white)
        --for page|film|print|game    how far to push: simple and light on a page (that is the normal case), realistic in a film
        --close a.png b.png           close-ups; a still for film, print or a game needs them (or --no-close "why"), and the lower score counts
        --model piece.npz             the 3D piece behind the picture: is it light enough for a page?
  desk.py sweep [--since 7d] [--dry]     graphics on our sites that nobody has looked at yet; prints only what is off
  desk.py flags                      what is still flagged
  desk.py show  <number...> [--file x.mp4]     a flag made ready for the owner's page: two pictures, the place to circle, the words
  desk.py drop  <number...> "why"    Claude looked at the real page and the flag is wrong: the owner never hears of it
  desk.py told  <number...>          the owner has heard of these flags: a week of quiet about them
  desk.py word  <number> ok|redo ["why"]      the owner's word on a verdict; it wins, and the director learns from it
  desk.py test                       does the director still see what the owner sees?

The eye is a fresh Claude that knows nothing of us or of who made the picture (`claude -p --safe-mode`, on the normal
subscription), three of them (five when they do not agree whether it can go), and the middle score counts. Each looks twice: first cold, without being told what it is looking
at, then with the brief, the blueprint, the family beside it, and the owner's earlier calls as the measure. Every look answers two questions
first: does it look the way it was meant to, and does it resemble what it is supposed to be? Then how close it is to the real thing, as somebody would
make it with their hands. A brief that says what it is made of by hand (hands: clay) is also asked: would people believe that, or is it a computer picture?
Every look also answers: could an ordinary visitor point at something and say "an AI made this"? Then it does not go out. A video is shown as moments in order
and as bursts of frames right after each other, where hands and letters change shape. What it goes by is in DIRECTOR.md.
DIRECTOR_MODEL picks another model than your usual one.
"""
import argparse, base64, datetime, hashlib, io, json, os, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
GITHUB = HERE.parent.parent                                   # the folder all our repos sit in
BRAIN = GITHUB / "galaxybrain" / "groundwork" / "art-director"    # verdicts are private: they live in the brain, not in this public repo
DESK = Path(os.environ.get("DIRECTOR_DESK") or (BRAIN if (GITHUB / "galaxybrain" / "groundwork").is_dir() else HERE / "desk"))
WAITING = Path.home() / ".galaxybrain" / "art" / "waiting.json"
SHEETS = HERE / "desk" / "sheets"                             # the pictures the director was shown; not in git
STAGE = (28, 30, 36)                                          # the dark stage of our headers
GO, ROUND = 80, 60
RUN = 8                                                       # frames in a burst: long enough to see somebody turn round
MOVES = (".mp4", ".webm", ".mov", ".m4v", ".gif")
SAYS = {"go": "let it go", "round": "one round", "stop": "stop"}
PLACES = {"page": "a web page, where it is one of several small things and the page has to open fast", "film": "a film or a picture that is rendered once and shown large, on social media or on a stage",
          "print": "print, seen from close up", "game": "a game, drawn live, large on the screen"}
HEAVY = {"picture": 1000, "film": 8000, "points": 10000}         # for a page: KB of a picture, KB of a video, points of a live 3D piece


def with_pictures(videos=False):
    """Pillow (and OpenCV for videos) live in the 3D kit's own Python; start again with that one when this one has none."""
    try:
        import PIL  # noqa: F401
        if videos:
            import cv2  # noqa: F401
    except ImportError:
        for p in ("bin/python", "Scripts/python.exe"):
            py = HERE.parent / "3D modelling" / "tools" / "venv" / p
            if py.exists() and not os.environ.get("DESK_AGAIN"):
                sys.exit(subprocess.run([str(py), *sys.argv], env={**os.environ, "DESK_AGAIN": "1"}).returncode)
        sys.exit("Needs Pillow and OpenCV: run ./fetch-tools.sh in '3D modelling' once.")


# ---------------------------------------------------------------- the eye

def ask(text, pictures, schema, tries=2):
    """One question to a fresh Claude, with pictures; the answer as a dict."""
    exe = shutil.which("claude") or str(Path.home() / ".local/bin/claude")
    content = [{"type": "text", "text": text}] + [
        {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(p).decode()}} for p in pictures]
    line = json.dumps({"type": "user", "message": {"role": "user", "content": content}}) + "\n"
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CODE_SESSION_ID", "CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT")}
    cmd = [exe, "-p", "--safe-mode", "--tools", "", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
           "--no-session-persistence", "--system-prompt", (HERE / "DIRECTOR.md").read_text(encoding="utf-8"), "--json-schema", json.dumps(schema)]
    if os.environ.get("DIRECTOR_MODEL"):
        cmd += ["--model", os.environ["DIRECTOR_MODEL"]]
    trouble = ""
    for n in range(tries):
        try:
            r = subprocess.run(cmd, input=line, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=240, cwd=str(Path.home()))
        except subprocess.TimeoutExpired:
            trouble = "no answer in 4 minutes"; continue
        ends = [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{") and '"type":"result"' in x.replace(" ", "")]
        if ends and ends[-1].get("structured_output"):
            return ends[-1]["structured_output"]
        trouble = (ends[-1].get("result") if ends else r.stderr)[-400:]; time.sleep(3)
    sys.exit(f"The director could not look: {trouble}")


def obj(**props):
    return {"type": "object", "properties": props, "required": [k for k in props if k != "next_time"], "additionalProperties": False}


TEXT = {"type": "string"}
COLD = obj(what=TEXT, first=TEXT)
FIX = {"type": "array", "items": obj(part=TEXT, now=TEXT, make_it=TEXT)}
WHO = ["nobody", "a professional", "anyone"]
CLOSE = {"type": "integer"}
ANSWER = ["yes", "nearly", "no"]
MADE = ["by hand", "in doubt", "a computer"]
THROUGH = ["nothing", "small", "at once"]                    # does anything pass through anything else
VERDICT = obj(meant={"type": "string", "enum": ANSWER}, meant_why=TEXT, resembles={"type": "string", "enum": ANSWER}, resembles_why=TEXT, real=TEXT, ai={"type": "string", "enum": WHO}, tell=TEXT, through={"type": "string", "enum": THROUGH}, through_what=TEXT, score={"type": "integer"}, why=TEXT, laugh=TEXT, fix=FIX, next_time=TEXT)


def cold(sheet, moving=False, hands=""):
    shown = "It is a short video; these are moments from it, in order." if moving else "On the left it has the size it has on the page, on the right the same thing is enlarged."
    return ask(f"You see this for the first time, on a web page. Nobody has told you what it is. {shown}\n\nwhat: what is it, in at most eight words, as exactly as you can name it?\n"
               "first: what strikes you first, good or bad, in one plain sentence?"
               + ("\nmade: how do you think this came about? \"by hand\": somebody made it with their hands and took a photograph of it; \"a computer\": it is a computer picture of something made up; \"in doubt\": you really cannot tell.\n"
                  "tells: what makes you say so, and where on it, in one plain sentence." if hands else ""), [sheet], obj(what=TEXT, first=TEXT, made={"type": "string", "enum": MADE}, tells=TEXT) if hands else COLD)


def jury(b, stage, small, sheets, labels, but=(), seats=3, moving=False, near=()):
    """Three fresh looks, the middle one counts: one look alone is ten points up or down by chance. When they stand on both sides of the line, two more look."""
    owner, calls = anchors(but)
    def one(_):
        first = cold(small, moving, b.get("hands"))
        return {**judge(b, stage, sheets, first, labels, owner, calls, near), "cold": first}
    with ThreadPoolExecutor(seats) as pool:
        votes = list(pool.map(one, range(seats))); torn = min(v["score"] for v in votes) < GO <= max(v["score"] for v in votes)
        votes = sorted(votes + (list(pool.map(one, range(2))) if torn else []), key=lambda v: v["score"])
    mid = votes[len(votes) // 2]
    for k, words, order in (("ai", "tell", WHO), ("meant", "meant_why", ANSWER), ("resembles", "resembles_why", ANSWER), ("made", "tells", MADE), ("through", "through_what", THROUGH)):
        if k in mid:                                          # the middle opinion here too, with the words of somebody who holds it
            x = sorted((v[k] for v in votes), key=order.index)[len(votes) // 2]; mid = mid if x == mid[k] else {**mid, k: x, words: next(v[words] for v in votes if v[k] == x)}
    return {**mid, "votes": [v["score"] for v in votes]}


def anchors(but=()):
    """The owner's earlier calls as one sheet with numbers, and what was said about each."""
    c = json.loads((HERE / "calibration" / "verdicts.json").read_text(encoding="utf-8"))["pieces"]
    c = [x for x in c if x["name"] not in but]
    return jpg(lay([[(str(k), fit(picture(HERE / "calibration" / x["picture"]), 300, 300)) for k, x in enumerate(c, 1)]])), "\n".join(
        f"{k}. {x['name']}: \"{x['said']}\" ({SAYS[x['owner'][0]]})" for k, x in enumerate(c, 1))


NEAR = """
Then come the close-ups: spots of the same piece where parts meet, seen from near. It will be shown this large, so here the rule that a flaw found only in the enlargement costs nothing does not hold.
close: 0 to 100 for the close-ups alone. Ask of every one: is each part a clean thing of its own, or do they melt into each other? Does every strap, rod and screw begin and end somewhere? Can you name each material, and does it wear where a hand would touch it? Start at 85 and go down for what somebody would notice who looks at one of them for three seconds. When close is below 80, the first fix is about what the close-ups show."""


def behind(b):
    """What it is meant to be, in the words of the brief."""
    return "".join(f"\n{says}: {b[k]}." for k, says in (("meant", "What it is meant to look like"), ("real", "The real thing behind it")) if b.get(k))


HANDS = """
It is meant to be made by hand, out of {hands}, and people should believe that, or at least be very much in doubt. {seen}
warp: a pose that was bent instead of made. Look at every joint, the neck and the corners of the mouth: where are strokes, patterns or skin stretched, twisted, pinched, swollen or run together in a swirl? Name the place and what it does there. An empty string when nowhere."""


def judge(b, stage, sheets, first, labels, owner, calls, near=()):
    hands = b.get("hands"); photos = [jpg(lay([[("the real thing", fit(picture(f), 620, 520)) for f in b["photos"][:3]]]))] if b.get("photos") else []
    asked = f"The piece: {b['name']}." + behind(b) + (f"\nWhere it goes: {b['where']}." if b.get("where") else "") + f"\nIt is for: {PLACES[b.get('for', 'page')]}." + (f"\n\n{b['text']}" if b.get("text") else "")
    what = {"idea": "This is a flat idea picture. It decides what will be built; it is not the final piece.",
            "build": "This is the built piece. Compare it with what was asked for" + (" and with the approved blueprint on the sheet." if b.get("blueprint") else "."),
            "page": "This is going on a page, or is already there."}[stage]
    said = f"Somebody who had not been told what it is looked at it for a second and said: \"{first['what'].rstrip('.')}. {first['first']}\""
    v = ask(f"{asked}\n\n{what}\n\n{labels}\n\nThe last picture shows earlier pieces, and this is what the owner said about them. It is your measure:\n{calls}\n\n{said}\n\nJudge the piece, not the family beside it.\n"
            + ("The last picture but one shows photographs of the real thing. They are for the question \"real\" and no other: the piece is not meant to look like a photograph.\n" if photos else "") +
            "meant: the first question, does it look the way it was meant to look? yes, nearly or no.\nmeant_why: what carries that or what spoils it, in one plain sentence.\n"
            "resembles: the second question, does it resemble what it is supposed to be? yes, nearly or no.\nresembles_why: the same, in one plain sentence.\n"
            "real: held next to the real thing, as somebody who loves it would make it with their hands: what is right, and what is not? At most two sentences. An empty string when nothing real stands behind the piece.\n"
            "ai: the one-prompt test. Who could point at something in it and say \"an AI made this\": nobody, a professional, or anyone (an ordinary visitor who was not told to look for it)?\n"
            "tell: what they would point at, and where; in a video also at which second. An empty string when nobody could.\n"
            "through: does any solid thing pass through another one: a cable or a rod through a part, a hand through a body or a plate, one piece of furniture in the next, a foot in the floor? nothing; small (there, but one has to look); at once (a visitor sees it straight away). A joint, a plug in its hole or clay pressed onto clay is nothing. Say so only when you see it, not when one thing merely hides another.\nthrough_what: what goes through what, and where. An empty string when nothing does.\n"
            "score: 0 to 100.\nwhy: the one sentence you would say out loud, at most 25 words.\n"
            "laugh: only if people who love the real thing would pass the picture around to make fun of it: what about it? Otherwise, and that is the normal case, an empty string.\n"
            "fix: at most three; an empty list when you let it go.\nnext_time: one remark for later, only if it is worth it, otherwise an empty string."
            + (HANDS.format(hands=hands, seen=f"The one who saw it cold was asked how it was made and said: {first['made']}. \"{first['tells']}\"") if hands else "") + (NEAR if near else "") + taste(), [*sheets, *near, *photos, owner],
            {**VERDICT, "properties": {**VERDICT["properties"], **more}, "required": [*VERDICT["required"], *more]} if (more := {**({"warp": TEXT} if hands else {}), **({"close": CLOSE} if near else {})}) else VERDICT)
    if near:                                                  # a piece is as good as it is from near
        v["far"] = v["score"]; v["score"] = min(v["score"], v["close"])
    if v["laugh"].strip() or "no" in (v["meant"], v["resembles"]):      # the laugh test wins over a kind score, and so do the two first questions
        v["score"] = min(v["score"], ROUND - 5)
    if hands:                                                 # the word of somebody who did not know what it was meant to be
        v["made"], v["tells"] = first["made"], first["tells"]; v["score"] = min(v["score"], GO - 8) if v["made"] == "a computer" else v["score"]
    if v["ai"] == "anyone":                                   # and so does the one-prompt test
        v["score"] = min(v["score"], GO - 8)
    if v["through"] != "nothing":                             # the owner's rule: nothing goes through anything else, however nice the rest is
        v["score"] = min(v["score"], ROUND - 5 if v["through"] == "at once" else GO - 8)
    v["verdict"] = "go" if v["score"] >= GO else "round" if v["score"] >= ROUND else "stop"
    v["fix"] = [] if v["verdict"] == "go" else v["fix"][:3]
    return v


def taste():
    """The owner's own calls, newest last: where they differ from the director's, they are right."""
    calls = [e for e in log() if e.get("note")][-12:]
    return "" if not calls else "\n\nEarlier calls by the owner. Where they differ from what you would say, the owner is right:\n" + "\n".join(
        f"- {e['piece']}: you said {e['score']}, the owner said \"{'fine' if e['word'] == 'ok' else 'redo'}: {e['note']}\"" for e in calls)


# ---------------------------------------------------------------- the sheets it is shown

def picture(p):
    from PIL import Image
    im = Image.open(io.BytesIO(p) if isinstance(p, bytes) else p)
    im = im.convert("RGBA")
    box = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    return im.crop(box) if box else im


def fit(im, w, h):
    from PIL import Image
    k = min(w / im.width, h / im.height)
    return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)


def on_white(im):
    """For pages with a light ground: the picture on a white plate with some air around it."""
    from PIL import Image
    a = round(.08 * max(im.size)); plate = Image.new("RGBA", (im.width + 2 * a, im.height + 2 * a), (255, 255, 255, 255)); plate.alpha_composite(im, (a, a))
    return plate


def lay(cells, gap=24, words=True):
    """cells: rows of (label, picture). One dark sheet, everything standing on the same line."""
    from PIL import Image, ImageDraw, ImageFont
    try:
        font = ImageFont.load_default(20)
    except TypeError:
        font = ImageFont.load_default()
    top = 34 if words else 0
    rows = [(sum(im.width + gap for _, im in r) + gap, max(im.height for _, im in r) + gap + top) for r in cells]
    sheet = Image.new("RGB", (max(w for w, _ in rows), sum(h for _, h in rows) + gap), STAGE); d = ImageDraw.Draw(sheet); y = gap
    for r, (w, h) in zip(cells, rows):
        x = gap + (sheet.width - w) // 2
        for label, im in r:
            if words:
                d.text((x, y), label, font=font, fill=(214, 218, 228))
            sheet.paste(im, (x, y + h - gap - im.height), im); x += im.width + gap
        y += h
    return sheet


def jpg(sheet, name=None):
    if max(sheet.size) > 1900:
        sheet = fit(sheet, 1900, 1900)
    b = io.BytesIO(); sheet.save(b, "JPEG", quality=90)
    if name:
        SHEETS.mkdir(parents=True, exist_ok=True); (SHEETS / f"{name}.jpg").write_bytes(b.getvalue())
    return b.getvalue()


def cold_sheet(im, size):
    big = min(900, 2 * max(im.size)) if max(im.size) > size else 2 * size         # a small file is never blown up more than twice
    return lay([[("", fit(im, size, size)), ("", fit(im, big, big))]], gap=60, words=False)


def film(path):
    """A video, the way a visitor meets it: twelve moments in order, and three bursts (RUN frames right after each other) where most is moving."""
    import cv2
    from PIL import Image
    c = cv2.VideoCapture(str(path)); fps = c.get(cv2.CAP_PROP_FPS) or 25; n = int(c.get(cv2.CAP_PROP_FRAME_COUNT)); step = max(1, round(fps * .1)); long_ = n > 4000; move = {}
    if long_:                                                 # a long one is only opened here and there
        for k in range(0, n - 6 * step, n // 60):
            c.set(cv2.CAP_PROP_POS_FRAMES, k); two = [c.read()[1] for _ in range(2)]; small = [cv2.resize(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY), (96, 54)) for x in two if x is not None]
            move[k] = float(cv2.absdiff(*small).mean()) if len(small) == 2 else 0
    else:
        n, last = 0, None
        while True:
            ok, x = c.read()
            if not ok:
                break
            x = cv2.resize(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY), (96, 54)); move[n] = 0. if last is None else float(cv2.absdiff(x, last).mean()); last = x; n += 1
    if not n:
        sys.exit(f"Cannot open the video {path}.")
    whole = (RUN - 1) * step + 1; cut = 6 * (sorted(move.values())[len(move) // 2] + 2); bursts = []
    for k in sorted(move, key=lambda k: -(move[k] if long_ else sum(move.get(k + i, 0) for i in range(whole)))):
        if k + whole <= n and all(abs(k - j) > max(whole, n // 8) for j in bursts) and (move[k] < cut if long_ else max(move.get(k + i, 0) for i in range(1, whole)) < cut):
            bursts.append(k)
        if len(bursts) == 3:
            break
    moments = sorted({min(n - 1, int(n * (i + .5) / 12)) for i in range(12)}); want = set(moments) | {k + i * step for k in bursts for i in range(RUN)}; got = {}; c.release(); c = cv2.VideoCapture(str(path))
    if long_:
        for k in sorted(want):
            c.set(cv2.CAP_PROP_POS_FRAMES, k); ok, x = c.read(); got.update({k: x} if ok else {})
    else:
        for k in range(n):
            ok, x = c.read()
            if ok and k in want:
                got[k] = x
    pic = lambda k: (f"{k / fps:.1f} s", Image.fromarray(cv2.cvtColor(got[k], cv2.COLOR_BGR2RGB)).convert("RGBA"))
    return [pic(k) for k in moments if k in got], [[pic(k + i * step) for i in range(RUN) if k + i * step in got] for k in sorted(bursts)]


def film_sheets(path, name=None):
    """(first look, sheets for the second look, what is on them, the first moment as a still)"""
    moments, bursts = film(path); small = lambda cells, w, per: [[(t, fit(im, w, w)) for t, im in cells[i:i + per]] for i in range(0, len(cells), per)]
    sheets = [jpg(lay(small(moments, 460, 4)), name)] + [jpg(lay(small(r, 460, 4)), name and f"{name}-burst-{i}") for i, r in enumerate(bursts, 1)]
    return jpg(lay(small(moments[::2], 620, 3))), sheets, "The first picture shows moments of the video in order, with the second they are at" + (
        f"; each of the next ones is a burst, {RUN} frames right after each other, a tenth of a second apart: follow hands, faces, letters and things from one frame to the next. "
        "Somebody who turns round shows their back for a moment, without a face: that is a turn, not a mistake." if bursts else "."), moments[len(moments) // 2][1]


# ---------------------------------------------------------------- briefs, and the desk's memory

def brief(path):
    """A brief: 'key: value' lines on top (where, size, family, blueprint), then what was asked for, in plain words."""
    p = Path(path)
    p = p if p.exists() else HERE / path
    t = p.read_text(encoding="utf-8"); b = {"name": re.search(r"^# (.+)$", t, re.M).group(1).strip(), "file": p.name}
    head, _, body = t.partition("\n## ")
    for k, v in re.findall(r"^(\w+): *(.+)$", head, re.M):
        b[k] = v.strip()
    for k in ("family", "blueprint", "photos"):
        if b.get(k):
            files = [HERE / f.strip() for f in b[k].split(",")]
            b[k] = [f for f in files if f.exists()]
    b["text"] = ("## " + body).strip() if body else ""
    return b


def log():
    f = DESK / "log.jsonl"
    return [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()] if f.exists() else []


def keep(entries, why):
    """Write the whole log back and send it on, so that every machine has the same desk."""
    DESK.mkdir(parents=True, exist_ok=True); f = DESK / "log.jsonl"
    f.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entries), encoding="utf-8"); share([f], why)


def share(files, why):
    if DESK != BRAIN or os.environ.get("DESK_NO_PUSH"):
        return False
    root = BRAIN.parent.parent
    git = lambda *a: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60).returncode
    rel = [str(f.relative_to(root)).replace("\\", "/") for f in files if f.exists()]
    try:
        if git("add", "--", *rel) or git("commit", "-q", "-m", why, "-m", "Co-Authored-By: Claude Code <noreply@anthropic.com>", "--", *rel):
            return False
        if git("push", "-q", "origin", "HEAD:main"):
            git("pull", "-q", "--rebase", "--autostash"); return git("push", "-q", "origin", "HEAD:main") == 0
        return True
    except (OSError, subprocess.SubprocessError):
        return False


def record(piece, stage, builder, first, v, pics, **more):
    es = log(); n = max([e["n"] for e in es] or [0]) + 1
    e = {"n": n, "when": f"{datetime.datetime.now():%Y-%m-%d %H:%M}", "piece": piece, "stage": stage, "builder": builder, "score": v["score"], "verdict": v["verdict"],
         "why": v["why"], "ai": v.get("ai", ""), "tell": v.get("tell", ""), "laugh": v["laugh"], "fix": v["fix"], "next_time": v.get("next_time", ""), "cold": first, "pictures": pics, "word": "", "note": "",
         **{k: v[k] for k in ("meant", "meant_why", "resembles", "resembles_why", "real", "made", "tells", "warp", "through_what") if v.get(k)}, **more}
    keep(es + [e], f"Art director: {piece}, {stage}"); return e


def questions(e, by="   "):
    """The two questions, and what follows from them."""
    for k, words, says in (("meant", "meant_why", "looks the way it was meant to"), ("resembles", "resembles_why", "resembles what it is supposed to be"), ("made", "tells", "how somebody thinks it was made")):
        if e.get(k):
            print(f"{by}{says}: {e[k].upper() if e[k] in ('no', 'a computer') else e[k]}. {e[words]}")
    for k, says in (("real", "next to the real thing"), ("warp", "bent, not made"), ("through_what", "goes through something else")):
        if e.get(k, "").strip():
            print(f"{by}{says}: {e[k]}")


def tell(e):
    print(f"\n#{e['n']}  {e['piece']}  ({e['stage']})\n{e['score']}  {SAYS[e['verdict']].upper()}: {e['why']}")
    print(f"   seen cold: {e['cold']['what']}. {e['cold']['first']}"); questions(e)
    if e.get("close") is not None:
        print(f"   from far {e['far']}, from near {e['close']}: the lower one counts")
    if e.get("ai"):
        print("   looks made by AI: " + {"nobody": "no", "a professional": "only a professional could tell", "anyone": "ANYONE can tell"}[e["ai"]] + (f" ({e['tell'].rstrip('.')})" if e["ai"] != "nobody" and e["tell"].strip() else ""))
    if e["laugh"].strip():
        print(f"   people who know it: {e['laugh']}")
    for i, f in enumerate(e["fix"], 1):
        print(f"   {i}. {f['part']}: {f['now']} -> {f['make_it']}")
    if e.get("next_time", "").strip():
        print(f"   next time: {e['next_time']}")


def sha(b):
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()    # the same number git gives the file


def weight(path=None, kb=0, model=None):
    """What a visitor has to load. Plain arithmetic, no opinion: the words for the builder when it is too much for a page, otherwise ''."""
    if model:
        import numpy as np
        n = len(np.load(model, allow_pickle=True)["p"]); return f"{n:,} points; a live piece on a page has {HEAVY['points']:,} at most" if n > HEAVY["points"] else ""
    top = HEAVY["film" if str(path).lower().endswith(MOVES) else "picture"]; return f"{kb / 1000:.1f} MB; {top / 1000:.0f} MB is the most for a page" if kb > top else ""


# ---------------------------------------------------------------- what you can ask for

def look(a):
    b = brief(a.brief) if a.brief else {"name": a.name or Path(a.pictures[0]).stem, "text": f"## Asked for\n{a.asked}" if a.asked else "", "where": a.where}
    b["for"] = a.use or b.get("for") or "page"; heavy = [w for w in (weight(model=a.model) if a.model else "", weight(a.pictures[0], len(Path(a.pictures[0]).read_bytes()) / 1000) if a.stage == "page" else "") if w] if b["for"] == "page" else []
    raw = [Path(p).read_bytes() for p in a.pictures]; size = int(b.get("size") or a.size); moving = a.pictures[0].lower().endswith(MOVES)
    if a.stage == "build" and b["for"] != "page" and not moving and not a.close and not a.no_close:
        sys.exit(f"This is for {PLACES[b['for']]}: it needs close-ups. Add --close close-1.png close-2.png ... (two to six, of the spots where parts meet; '3D modelling/scripts/props/photos.py' takes them), or --no-close \"why\".")
    name = f"{datetime.datetime.now():%m%d-%H%M%S}-{re.sub(r'[^a-z0-9]+', '-', b['name'].lower()).strip('-')[:40]}"
    if moving:
        small, sheets, labels, _ = film_sheets(a.pictures[0], name)
    else:
        small, sheets, labels = still_sheets([on_white(picture(r)) if a.light else picture(r) for r in raw], b, a.stage, size, name, {Path(p).resolve() for p in a.pictures})
    near = close_sheets(a.close, b, name) if a.close else []
    v = jury(b, a.stage, small, sheets, labels, moving=moving, near=near)
    before = [e for e in log() if e["piece"] == b["name"] and e["stage"] == a.stage and not e["word"]]
    e = record(b["name"], a.stage, a.builder, v["cold"], v, [{"file": Path(p).name, "sha": sha(r)} for p, r in zip(a.pictures, raw)], sheet=name, votes=v["votes"], **({"close": v["close"], "far": v["far"]} if near else {"no_close": a.no_close} if a.no_close else {})); tell(e)
    for w in heavy:
        print(f"   TOO HEAVY for a page: {w}. Make it lighter before it goes on, the look stays.")
    if e["verdict"] == "round" and before and before[-1]["verdict"] == "round":
        print("   Second time round: no third one. Show it to the owner as it is, with these notes.")
    return e


def close_sheets(files, b, name):
    """The close-ups, two on a sheet and large; the concept and the whole piece stand side by side on the main sheet."""
    ims = [picture(Path(f).read_bytes()) for f in files[:6]]
    return [jpg(lay([[(f"close-up {i + k + 1}", fit(im, 900, 900)) for k, im in enumerate(ims[i:i + 2])]]), f"{name}-close-{i // 2 + 1}") for i in range(0, len(ims), 2)]


def still_sheets(ims, b, stage, size, name=None, own=()):
    """The same four things for a still: first look, sheets, what is on them."""
    top, words = [], []
    if stage != "idea" and b.get("blueprint"):
        top.append(("BLUEPRINT", fit(picture(b["blueprint"][0]), 700, 700))); words.append("the approved blueprint")
    top += [("THE PIECE", fit(ims[0], 700, 700)), ("size on the page", fit(ims[0], size, size))]; words.append("the piece, large and in the size it has on the page")
    many = len(ims) > 5                                       # a place with many rooms: each has to be seen, not guessed from a stamp
    for k, im in enumerate([] if many else ims[1:5], 1):
        top.append((f"side {k}", fit(im, 420, 420)))
    if len(ims) > 1 and not many:
        words.append("the piece from other sides")
    rows = [top]; fam = [f for f in b.get("family") or [] if f.resolve() not in own]
    if fam:
        rows.append([("family, approved" if not k else "", fit(picture(f), 230, 230)) for k, f in enumerate(fam[:6])]); words.append("in the lower row the approved family it joins")
    sheets = [jpg(lay(rows), name)]; labels = "On the first picture: " + ", ".join(words) + "."
    if max(ims[0].size) > 1000 and not fam:                   # a scene hides its almost-words and odd hands in the corners
        sheets.append(jpg(lay([[("", fit(ims[0], 1560, 1560))]], gap=0, words=False))); labels += " The next picture is the piece alone, as large as we have it."
    if many:
        sheets += [jpg(lay([[(f"view {i + j + k + 1}", fit(im, 800, 800)) for k, im in enumerate(ims[i + j:i + j + 2])] for j in (0, 2) if ims[i + j:]])) for i in range(1, len(ims), 4)]; labels += f" After that come {len(ims) - 1} more views of the same place, four on a picture."
    return jpg(cold_sheet(ims[0], size)), sheets, labels


def unbuildable(path):
    """Is it one whole thing on a plain ground? Plain arithmetic, no opinion."""
    sys.path.insert(0, str(HERE.parent / "3D modelling" / "scripts" / "props"))
    try:
        import match
    except ImportError:
        return ["OpenCV is missing, so nobody measured whether the picture shows one whole thing on a plain ground"]
    return match.concept(str(path))


def pick(a):
    b = brief(a.brief); raw = [Path(p).read_bytes() for p in a.pictures]; ims = [picture(r) for r in raw]
    rows = [[(str(k), fit(im, 640, 640)) for k, im in enumerate(ims, 1)]]
    if b.get("family"):
        rows.append([("family, approved" if not k else "", fit(picture(f), 230, 230)) for k, f in enumerate(b["family"][:6])])
    name = f"{datetime.datetime.now():%m%d-%H%M%S}-pick"
    r = ask(f"The piece: {b['name']}.\nWhere it goes: {b.get('where', '')}.{behind(b)}\n\n{b['text']}\n\nThe sheet shows {len(ims)} flat ideas, numbered, and under them the approved family the piece "
            "will join. One of them becomes the blueprint that a 3D builder works from. After the sheet, each idea follows once more on its own, in the same order.\n\n"
            "ideas: for each number a score (0 to 100) and one plain sentence. Ask the two questions first: does it look the way it was meant to look, and does it resemble what it is supposed to be?\nbest: the number to build from; 0 when none reaches 80.\n"
            "keep: what the builder must take over from it, at most four short points.\ncorrect: what the builder must do better than the picture, at most three; it may be empty.",
            [jpg(lay(rows), name)] + [jpg(fit(im, 1000, 1000).convert("RGB") if im.mode == "RGB" else lay([[("", fit(im, 1000, 1000))]], words=False)) for im in ims],
            obj(ideas={"type": "array", "items": obj(number={"type": "integer"}, score={"type": "integer"}, why=TEXT)}, best={"type": "integer"}, keep={"type": "array", "items": TEXT}, correct={"type": "array", "items": TEXT}))
    for i in r["ideas"]:
        print(f"{'>' if i['number'] == r['best'] else ' '} {i['number']}. {i['score']}  {Path(a.pictures[i['number'] - 1]).name}: {i['why']}")
    print("keep:    " + "\n         ".join(r["keep"]) + "\ncorrect: " + ("\n         ".join(r["correct"]) or "nothing"))
    for t in unbuildable(a.pictures[r["best"] - 1]) if r["best"] and a.object else []:
        print("before anybody builds from it: " + t)
    if r["best"]:
        i = next(x for x in r["ideas"] if x["number"] == r["best"]); s = i["score"]
        record(b["name"], "idea", a.builder, {"what": "", "first": ""}, {"score": s, "verdict": "go" if s >= GO else "round" if s >= ROUND else "stop", "why": i["why"], "laugh": "", "fix": []},
               [{"file": Path(a.pictures[r["best"] - 1]).name, "sha": sha(raw[r["best"] - 1])}], sheet=name, ideas=r["ideas"], keep=r["keep"], correct=r["correct"])
    else:
        print("None is good enough to build from. Change the words of the request, not the bar.")


def word(a):
    es = log(); hit = [e for e in es if e["n"] == a.number]
    if not hit:
        sys.exit(f"No verdict number {a.number}.")
    hit[0]["word"], hit[0]["note"] = a.word, a.note or ""; keep(es, f"Art director: the owner's word on #{a.number}")
    print(f"#{a.number} {hit[0]['piece']}: {a.word}" + (f", {a.note}" if a.note else ""))


# ---------------------------------------------------------------- everything else that goes on our sites

def git(repo, *a, raw=False, ok=False):
    r = subprocess.run(["git", "-C", str(repo), *a], capture_output=True, stdin=subprocess.DEVNULL, timeout=300)
    return r.returncode == 0 if ok else r.stdout if raw else r.stdout.decode("utf-8", "replace").strip()


def unseen(fetch=False, since=None):
    """Pictures that came onto the sites since the director last looked: [(site, path, sha)], and where each repo stands now."""
    sites = json.loads((HERE / "sites.json").read_text(encoding="utf-8")); f = DESK / "seen.json"
    seen = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    known = {p["sha"] for e in log() for p in e["pictures"]}; found, now, left_out, twins = [], {}, 0, set()
    for folder, site in sites["repos"].items():
        repo = GITHUB / folder
        if not (repo / ".git").exists():
            continue
        if fetch:
            git(repo, "fetch", "-q", "origin", "main")
        head = git(repo, "rev-parse", "origin/main"); start = seen.get(folder)
        if since or not start:
            days = int(re.sub(r"\D", "", since or "7")); start = git(repo, "rev-list", "-1", f"--before={days} days ago", "origin/main") or start
        if not head or not start:
            continue
        now[folder] = head
        rows = git(repo, "diff", "--raw", "--no-abbrev", "--no-renames", "-z", "--diff-filter=AM", start, head).split("\0")
        for info, path in zip(rows[::2], rows[1::2]):
            if not re.search(sites["pictures"], path, re.I) or not re.search(site["only"], path) or re.search(sites["skip"], path):
                continue
            new = info.split()[3]; twin = re.search(sites["once"], path); twin = twin and twin.group(0)
            if new in known or twin in twins:
                continue
            known.add(new); twins |= {twin} - {None}
            if path.lower().endswith(".svg"):
                left_out += 1; continue
            if path.lower().endswith(".webm") and git(repo, "cat-file", "-e", f"{head}:{path[:-5]}.mp4", ok=True):
                continue
            found.append((folder, path, new))
    return found, now, left_out


def sweep(a):
    """Twelve to a sheet, one quick look; what jumps out gets the jury. Only what is really off is written down and said."""
    sites = json.loads((HERE / "sites.json").read_text(encoding="utf-8")); names = sites["repos"]; found, now, svgs = unseen(fetch=True, since=a.since)
    print(f"{len(found)} graphics nobody has looked at yet" + (f" ({svgs} drawings in SVG not counted, they cannot be shown to the director)" if svgs else ""), flush=True)
    if a.dry:
        [print("  ", *x[:2]) for x in found]; return
    got, films, heavy = [], [], []
    for folder, path, s in found:
        blob = git(GITHUB / folder, "cat-file", "blob", s, raw=True); w = weight(path, len(blob) / 1000); heavy += [f"{folder}/{path}: {w}"] if w else []
        if path.lower().endswith(MOVES):
            f = Path(tempfile.mkdtemp()) / Path(path).name; f.write_bytes(blob); films.append((folder, path, s, f)); continue
        try:
            im = picture(blob)
        except Exception:
            continue
        if max(im.size) >= 64:
            got.append((folder, path, s, on_white(im) if re.search(sites["light"], path) else im))
    again = [(x, {"what": Path(x[1]).stem.replace("-", " ").replace("_", " ")}) for x in films]
    for k in range(0, len(got), 12):
        part = got[k:k + 12]; cells = [(str(n), fit(x[3], 360, 300)) for n, x in enumerate(part, 1)]
        r = ask(f"{len(part)} pictures that are on our web pages, numbered. You see them for the first time. For each number say what it is, in at most six words, and whether something about it jumps out "
                "at first sight that we would not want visitors to see, or that makes an ordinary visitor say \"an AI made this\" (odd: true or false). Most are fine. When odd is true, say in one short sentence what jumps out; otherwise leave why empty.",
                [jpg(lay([cells[i:i + 4] for i in range(0, len(cells), 4)]))], obj(pictures={"type": "array", "items": obj(number={"type": "integer"}, what=TEXT, odd={"type": "boolean"}, why=TEXT)}))
        again += [(part[x["number"] - 1], x) for x in r["pictures"] if x["odd"] and 0 < x["number"] <= len(part)]
    n = 0
    for (folder, path, s, im), x in again:
        b = {"name": x["what"], "where": f"{names[folder]['name']}, {path}", "text": ""}; tag = f"{datetime.datetime.now():%m%d-%H%M%S}-sweep-{n}"; moving = isinstance(im, Path)
        small, sheets, labels = film_sheets(im, tag)[:3] if moving else still_sheets([im], b, "page", min(400, max(im.size)), tag)
        v = jury(b, "page", small, sheets, labels, moving=moving)
        if v["verdict"] != "go":
            tell(record(x["what"], "page", "found", v["cold"], v, [{"file": f"{folder}/{path}", "sha": s}], sheet=tag, votes=v["votes"])); n += 1
        else:
            print(f"   looked twice, fine: {x['what']} ({folder}/{path})", flush=True)
    f = DESK / "seen.json"; old = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    DESK.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps({**old, **now}, indent=1), encoding="utf-8"); share([f], f"Art director: looked at {len(got)} graphics on the sites, {n} flagged"); left(0)
    print(f"\n{len(got)} pictures and {len(films)} videos looked at, {len(again)} of them twice, {n} flagged.")
    if heavy:
        print("Heavy, for Claude and not for the owner (check if a page really loads it, then make it smaller):\n   " + "\n   ".join(heavy))


def count(a):
    """For the session start: how many graphics nobody has looked at. Plain code, no AI, at most once a day. (The flags themselves the session start reads from the log.)"""
    if a.daily and WAITING.exists() and time.time() - WAITING.stat().st_mtime < 20 * 3600:
        return
    left(None); git(HERE.parent, "pull", "-q", "--ff-only"); left(len(unseen(fetch=True)[0]))      # the rules it goes by are the newest on every machine


def left(n):
    WAITING.parent.mkdir(parents=True, exist_ok=True)
    if n is None:
        return WAITING.touch()
    WAITING.write_text(json.dumps({"waiting": [f"{n} graphic{'' if n == 1 else 's'} on our sites the art director has not looked at yet. At a quiet moment run `python3 \"{HERE / 'desk.py'}\" sweep` in the background, "
                                               "look at the real page behind each flag, and tell the owner only what is left."] if n else []}, ensure_ascii=False), encoding="utf-8")


def open_flags():
    return [e for e in log() if e["stage"] == "page" and e["verdict"] != "go" and not e["word"] and not e.get("dropped")]


def drop(a):
    """A flag that turned out wrong when Claude looked at the real page. The owner never hears of it; the reason stays in the log."""
    es = log()
    for e in es:
        if e["n"] in a.numbers:
            e["dropped"] = a.why; print(f"#{e['n']} {e['piece']}: dropped, {a.why}")
    keep(es, "Art director: dropped " + ", ".join(f"#{n}" for n in a.numbers))


def told(a):
    """The owner has heard of these flags. They stay open and on the page; the session start does not bring them up again for a week."""
    es = log()
    for e in es:
        if e["n"] in a.numbers:
            e["told"] = f"{datetime.date.today():%Y-%m-%d}"
    keep(es, "Art director: told the owner about " + ", ".join(f"#{n}" for n in a.numbers)); print("Noted.")


def flags(a):
    es = open_flags()
    for e in es:
        tell(e); print(f"   {e['pictures'][0]['file']}")
    print(f"\n{len(es)} flagged." if es else "Nothing is flagged.")


# ---------------------------------------------------------------- the owner's page (desk-page/index.html): what is off, circled in red

def cut(im, cx, cy, side, light):
    """A square piece of a picture around one point; where the picture ends, the ground of its page."""
    from PIL import Image
    side = max(1, round(side)); o = Image.new("RGB", (side, side), (255, 255, 255) if light else STAGE); o.paste(im, (round(side / 2 - cx), round(side / 2 - cy)), im); return fit(o, 800, 800)


def point(im, f, light):
    """Where on the picture is it? (x, y, w, h) in pixels, or None when it is about all of it."""
    n = {"type": "number"}; flat = cut(im, im.width / 2, im.height / 2, max(im.size), light); r = ask(
        f"You looked at this before and said about \"{f['part']}\": {f['now']}\n\nNow point at it: the smallest box around what is off, in per cent of this square picture. x and y are its upper left corner, counted from the left "
        "and from the top edge, w and h are its width and height. If it is about the whole picture and not about one place, all four are 0.", [jpg(fit(flat, 1000, 1000))], obj(x=n, y=n, w=n, h=n))
    k = max(im.size) / 100; return (r["x"] * k - (max(im.size) - im.width) / 2, r["y"] * k - (max(im.size) - im.height) / 2, r["w"] * k, r["h"] * k) if r["w"] > 0 and r["h"] > 0 else None


def show(a):
    """Two pictures for each flag. A still: all of it, and a close-up. A video: a moment where it is right, and one where it is off."""
    es = {e["n"]: e for e in log()}; light = json.loads((HERE / "sites.json").read_text(encoding="utf-8"))["light"]; out = HERE / "desk" / "show"; out.mkdir(parents=True, exist_ok=True)
    for n in a.numbers:
        e = es[n]; file = e["pictures"][0]["file"]; folder, _, path = file.partition("/"); f = (e["fix"] or [{"part": e["piece"], "now": e["why"], "make_it": ""}])[0]
        src = Path(a.file) if a.file else Path(tempfile.mkdtemp()) / Path(file).name; white = a.light or bool(re.search(light, file))
        if not a.file:
            src.write_bytes(git(GITHUB / folder, "cat-file", "blob", e["pictures"][0]["sha"], raw=True))
        if str(src).lower().endswith(MOVES):
            moments, bursts = film(src); all_ = sorted({x[0]: x for x in moments + [x for b in bursts for x in b]}.values(), key=lambda x: float(x[0].split()[0])); cells = [(str(k), fit(im, 460, 460)) for k, (_, im) in enumerate(all_, 1)]
            r = ask(f"Moments of a video, numbered in order. You looked at it before and said about \"{f['part']}\": {f['now']}\n\noff: the number of the moment that shows this best.\n"
                    "right: the number of a moment in which the same thing is there and as it should be; 0 when there is none.", [jpg(lay([cells[i + j:i + j + 4] for j in range(0, len(cells[i:i + 12]), 4)])) for i in range(0, len(cells), 12)],
                    obj(off={"type": "integer"}, right={"type": "integer"}))
            (t, im), good = all_[min(max(r["off"], 1), len(all_)) - 1], all_[r["right"] - 1] if 0 < r["right"] <= len(all_) else None; b = point(im, f, white); w, h = im.size
            side = min(w, h) if max(w, h) > 1.25 * min(w, h) else max(w, h); mid = [min(max(c, side / 2), s - side / 2) if s > side else s / 2 for c, s in zip((b[0] + b[2] / 2, b[1] + b[3] / 2) if b else (w / 2, h / 2), (w, h))]
            pics = [(good[1], *mid, side, f"{good[0]}, right", None)] if good else []; pics.append((im, *mid, side, f"{t}, off", b))
        else:
            im = picture(src); b = point(im, f, white); w, h = im.size; pics = [(im, w / 2, h / 2, 1.06 * max(w, h), "all of it", None if b and max(b[2:]) < .7 * max(w, h) else b)]
            if b and max(b[2:]) < .7 * max(w, h):
                pics.append((im, b[0] + b[2] / 2, b[1] + b[3] / 2, min(max(1.6 * max(b[2:]), .3 * max(w, h)), 1.06 * max(w, h)), "close up", b))
        made = []
        for k, (im, cx, cy, side, cap, b) in enumerate(pics, 1):
            p = out / f"{n}-{k}.jpg"; p.write_bytes(jpg(cut(im, cx, cy, side, white))); ring = b and [round(100 * v / side, 1) for v in (b[0] - .1 * b[2] - cx + side / 2, b[1] - .1 * b[3] - cy + side / 2, 1.2 * b[2], 1.2 * b[3])]
            made.append({"src": str(p), "cap": cap, "alt": f"{e['piece']}, {cap}", **({"box": ring} if ring else {})})
        when = datetime.datetime.strptime(e["when"][:10], "%Y-%m-%d"); doc = {"n": n, "piece": e["piece"], "where": file, "score": e["score"], "verdict": e["verdict"], "why": e["why"], "cold": e["cold"]["first"], "ai": e["ai"], "tell": e["tell"], "fixes": e["fix"],
                                                                                "when": f"{when:%B} {when.day} {when.year}", "pictures": made}
        (out / f"{n}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8"); print(f"#{n} {e['piece']}: {out / f'{n}.json'}\n" + "\n".join(f"   {m['src']}  {m['cap']}{'  circle ' + str(m['box']) if 'box' in m else ''}" for m in made))
    print("\nLook at the pictures. Then upload them to the owner's page, put their addresses into src, say in 'where' in plain words where a visitor meets the piece, and write each one as looks/<number>.")


def test(a):
    """The owner's own verdicts from the past, and things that are bad on purpose. The director has to come to the same ones, without being shown the call on the piece in question."""
    c_ = json.loads((HERE / "calibration" / "verdicts.json").read_text(encoding="utf-8")); good = n = 0
    todo = [{**{k: c_[k] for k in ("family", "where", "asked", "size")}, **c} for c in c_["pieces"] + c_["spoiled"]] + c_["one_prompt"] + c_.get("by_hand", [])
    for c in todo:
        if a.only and a.only.lower() not in " ".join((c["name"], c["picture"], c.get("spoil", ""))).lower():
            continue
        im = spoil(picture(HERE / "calibration" / c["picture"]), c.get("spoil")); b = {"name": c["name"], "where": c["where"], "text": f"## Asked for\n{c['asked']}", **{k: c[k] for k in ("for", "meant", "real", "hands") if k in c}}
        b["family"] = [HERE / "calibration" / f for f in c.get("family", []) if f != c["picture"] and f not in c.get("not_beside", [])]
        v = jury(b, "page", *still_sheets([im], b, "page", c.get("size", 400)), but=(c["name"],)); n += 1
        ok = v["verdict"] in c["owner"] and (not c.get("about") or bool(re.search(c["about"], json.dumps(v["fix"]) + v["why"], re.I))) and (not c.get("ai") or v["ai"] in c["ai"]); good += ok
        print(f"{'ok ' if ok else 'NO '} {c['picture'] + (' (' + c['spoil'] + ')' if c.get('spoil') else ''):30} should be: {'/'.join(c['owner']):11} director: {v['score']} {v['verdict']} {v['votes']}  AI: {v['ai']}{', ' + v['tell'] if v['ai'] != 'nobody' else ''}\n       cold: {v['cold']['what']}. {v['cold']['first']}\n       {v['why']}\n       meant: {v['meant']}; resembles: {v['resembles']}" + (f"; made: {v['made']}, {v['tells']}; warp: {v['warp']}" if v.get("made") else "")
              + "".join(f"\n       - {f['part']}: {f['now']} -> {f['make_it']}" for f in v["fix"]), flush=True)
    print(f"\n{good} of {n} as they should be.")
    return 0 if good == n else 1


def spoil(im, how):
    """A good piece broken on purpose: a director that lets this go is asleep."""
    from PIL import Image, ImageDraw
    w, h = im.size
    if how == "cut off":
        return im.crop((0, 0, round(w * .7), h))
    if how == "wheel gone":
        im = im.copy(); im.paste((0, 0, 0, 0), (round(w * .53), round(h * .62), round(w * .82), h)); return im
    if how == "fifth wheel":
        wheel = im.crop((round(w * .085), round(h * .50), round(w * .275), round(h * .705))); mask = Image.new("L", wheel.size); ImageDraw.Draw(mask).ellipse((2, 2, wheel.width - 3, wheel.height - 3), fill=255)
        im = im.copy(); im.paste(wheel, (round(w * .31), round(h * .60)), mask); return im
    if how == "bumper sticks out":
        a, b = (round(w * .775), round(h * .595)), (round(w * .98), round(h * .735)); part = im.crop((*a, *b)); k = 1.75; big = part.resize((round(part.width * k), round(part.height * k)), Image.LANCZOS)
        d = Image.new("L", part.size); ImageDraw.Draw(d).polygon([(0, part.height * .78), (part.width, part.height * .02), (part.width, part.height * .32), (part.width * .1, part.height), (0, part.height)], fill=255); d = d.resize(big.size)
        out = Image.new("RGBA", (w + 70, h)); out.paste(im, (0, 0)); out.paste(big, (a[0] - round(part.width * .28), a[1] - round(part.height * .30)), d); return out
    if how == "arm gone":                                     # the torch hangs in the air
        im = im.copy(); hole = Image.new("L", im.size, 0); ImageDraw.Draw(hole).polygon([(round(w * x), round(h * y)) for x, y in ((.215, .095), (.25, .10), (.285, .14), (.32, .22), (.335, .262), (.30, .275), (.215, .283), (.185, .24), (.185, .215), (.205, .20))], fill=255)
        im.paste((0, 0, 0, 0), (0, 0, w, h), hole); return im
    if how == "blurred":
        return fit(fit(im, 26, 26), w, h)
    return im


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest="do", required=True)
    for n in ("pick", "look"):
        q = s.add_parser(n); q.add_argument("pictures", nargs="+"); q.add_argument("--brief"); q.add_argument("--builder", default="claude")
        if n == "pick":
            q.add_argument("--object", action="store_true", help="it will be built in 3D: one whole thing on a plain ground")
        if n == "look":
            q.add_argument("--name"); q.add_argument("--asked", default=""); q.add_argument("--where", default=""); q.add_argument("--stage", choices=("idea", "build", "page"), default="build"); q.add_argument("--size", type=int, default=300); q.add_argument("--light", action="store_true"); q.add_argument("--for", dest="use", choices=list(PLACES)); q.add_argument("--model"); q.add_argument("--close", nargs="+", metavar="PICTURE"); q.add_argument("--no-close", metavar="WHY")
    q = s.add_parser("word"); q.add_argument("number", type=int); q.add_argument("word", choices=("ok", "redo")); q.add_argument("note", nargs="?")
    q = s.add_parser("told"); q.add_argument("numbers", type=int, nargs="+")
    q = s.add_parser("drop"); q.add_argument("numbers", type=int, nargs="+"); q.add_argument("why"); s.add_parser("flags"); q = s.add_parser("show"); q.add_argument("numbers", type=int, nargs="+"); q.add_argument("--file"); q.add_argument("--light", action="store_true"); q = s.add_parser("test"); q.add_argument("--only")
    q = s.add_parser("sweep"); q.add_argument("--since"); q.add_argument("--dry", action="store_true"); q = s.add_parser("count"); q.add_argument("--daily", action="store_true")
    a = p.parse_args()
    if a.do in ("pick", "look", "test", "show") or a.do == "sweep" and not a.dry:
        with_pictures(videos=a.do in ("sweep", "show") or a.do == "look" and a.pictures[0].lower().endswith(MOVES))
    if a.do == "pick" and not a.brief:
        sys.exit("A pick needs a brief.")
    return {"pick": pick, "look": look, "word": word, "drop": drop, "told": told, "flags": flags, "show": show, "sweep": sweep, "count": count, "test": test}[a.do](a)


if __name__ == "__main__":
    for out in (sys.stdout, sys.stderr):
        try:
            out.reconfigure(encoding="utf-8")
        except AttributeError:
            pass
    r = main()
    sys.exit(r if isinstance(r, int) else 0)
