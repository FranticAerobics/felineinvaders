# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""The pub moves to another machine. The repo has everything the house is made from; what takes over an hour to make again travels as a kit of small pieces, through any drive.

    python carry.py pack [folder]        the browser version in pieces of 6.5 MB, into models/pub/raw/kit
    python carry.py unpack <folder>      the newest whole kit in the folder, put back where it belongs. The names of the files do not matter
    python carry.py news <folder>        ends well if the folder has a whole kit that is not the one in place here
    python carry.py mark gravy|house|walk      writes down which house a file was made from. make.sh does that
    python carry.py same gravy|house|walk      ends well if the file here is what the scripts would make now
"""
import datetime, glob, gzip, hashlib, io, os, re, sys, tarfile

HERE = os.path.dirname(os.path.abspath(__file__)); PUB = os.path.normpath(os.path.join(HERE, "../../models/pub")); RAW = os.path.join(PUB, "raw"); SIZE = 6_500_000
NOT_THE_HOUSE = ("carry.py", "check.py", "light.py", "look.py", "maps.py", "shoot.py", "walk.py", "web.py", "cameras.py", "lens.py", "eyes.py", "shot.py", "surfaces.py", "clip.py")      # they look at it, they do not build it
NOT_GRAVY = ("poses.py", "stage.py", "clip.py", "turntable.py", "pack.py", "reaching.py", "reaching_bones.py", "reaching.npz")          # what only photographs him, and a body the sleeping one takes nothing from
MADE = {"gravy": ("../gravy/gravy-lying.blend", "gravy.from"), "house": ("pub.blend", "house.from"), "walk": ("walk/rooms.json", "walk.from")}
PAGE = (".webp", ".shape.json", "rooms.json", "sizes.json", "round.json")


def word(what):
    """Gravy, or the house with him in it, in twelve letters: other scripts, another word."""
    h = hashlib.sha256(); g = os.path.join(HERE, "../gravy"); files = [f for q in ("*.py", "*.json", "*.npz") for f in glob.glob(os.path.join(g, q)) if os.path.basename(f) not in NOT_GRAVY]
    if what != "gravy": files += [f for f in glob.glob(os.path.join(HERE, "*.py")) if os.path.basename(f) not in NOT_THE_HOUSE]
    for f in sorted(files, key=os.path.basename):
        b = open(f, "rb").read(); h.update(os.path.basename(f).encode() + (b if f.endswith(".npz") else b.replace(b"\r\n", b"\n")))
    return h.hexdigest()[:12]


def mark(what): os.makedirs(RAW, exist_ok=True); open(os.path.join(RAW, MADE[what][1]), "w").write(word(what))


def same(what):
    f, note = (os.path.join(q, n) for q, n in zip((PUB, RAW), MADE[what])); return os.path.exists(f) and os.path.exists(note) and open(note).read().strip() == word(what)


def here(kit): open(os.path.join(RAW, "kit.here"), "w").write(kit)                             # the kit the browser version in this clone came from, or went into


def pack(to):
    if not os.path.exists(os.path.join(PUB, "walk/rooms.json")): sys.exit("There is no browser version here yet: ./make.sh walk")
    os.makedirs(to, exist_ok=True); [os.remove(f) for f in glob.glob(os.path.join(to, "pub-kit-*"))]; b = io.BytesIO(); walk = os.path.join(PUB, "walk")
    with tarfile.open(fileobj=b, mode="w:xz", preset=6) as t:
        for f in sorted(os.listdir(walk)):
            if f.endswith(PAGE): t.add(os.path.join(walk, f), "walk/" + f)
        for f in ("walk.from",):
            if os.path.exists(os.path.join(RAW, f)): t.add(os.path.join(RAW, f), "raw/" + f)
    b = b.getvalue(); n = -(-len(b) // SIZE); word = hashlib.sha256(b).hexdigest()[:12]
    here(word)
    for i in range(n):                                                       # as .gz, because a drive looks into a file to see what it is, and took a bare piece for a text
        f = os.path.join(to, f"pub-kit-{datetime.date.today()}-{word}-{i + 1}-of-{n}.gz"); p = gzip.compress(f"PUB KIT {datetime.date.today()} {word} {i + 1} {n}\n".encode() + b[i * SIZE:(i + 1) * SIZE], 1, mtime=0); open(f, "wb").write(p); print(hashlib.sha256(p).hexdigest(), len(p), f)


def newest(folder, must=True):
    kits = {}
    for f in glob.glob(os.path.join(folder, "*")):                           # a drive may hand the pieces back under other names: which one is which stands in its first line
        if not os.path.isfile(f) or open(f, "rb").read(2) != b"\x1f\x8b": continue
        try: head = gzip.open(f).read(60)
        except (OSError, EOFError): continue
        m = re.match(rb"PUB KIT (\d{4}-\d\d-\d\d) (\w{12}) (\d+) (\d+)\n", head)
        if m: kits.setdefault((m[1].decode(), m[2].decode(), int(m[4])), {})[int(m[3])] = (f, m.end())
    whole = [(k[0], max(os.path.getmtime(f) for f, _ in q.values()), k) for k, q in kits.items() if len(q) == k[2]]
    if not whole and not must: return None, None
    if not whole: sys.exit(f"No whole kit in {folder}: " + (", ".join(f"the one of {k[0]} has {len(q)} of {k[2]} pieces" for k, q in kits.items()) or "none of the files is a piece of one"))
    k = max(whole)[2]; return k, kits[k]


def news(folder): k, _ = newest(folder, False); f = os.path.join(RAW, "kit.here"); return bool(k) and not (os.path.exists(f) and open(f).read() == k[1] and os.path.exists(os.path.join(PUB, "walk/rooms.json")))


def unpack(folder):
    k, parts = newest(folder); b = b"".join(gzip.open(f).read()[skip:] for f, skip in (parts[i + 1] for i in range(k[2])))
    if hashlib.sha256(b).hexdigest()[:12] != k[1]: sys.exit("The pieces do not fit together: one of them came damaged. Fetch them again.")
    walk = os.path.join(PUB, "walk"); os.makedirs(RAW, exist_ok=True); os.makedirs(walk, exist_ok=True); [os.remove(os.path.join(walk, f)) for f in os.listdir(walk) if f.endswith(PAGE)]; n = 0
    with tarfile.open(fileobj=io.BytesIO(b), mode="r:xz") as t:
        for m in t.getmembers():
            if m.isfile() and re.fullmatch(r"(walk|raw)/[a-z0-9][a-z0-9.-]*", m.name): open(os.path.join(PUB, m.name), "wb").write(t.extractfile(m).read()); n += 1
    here(k[1]); print(f"The kit of {k[0]} is in place: {n} files")


if __name__ == "__main__":
    do, *a = sys.argv[1:] or ["help"]
    if do == "pack": pack(a[0] if a else os.path.join(RAW, "kit"))
    elif do == "unpack" and a: unpack(a[0])
    elif do == "news" and a: sys.exit(0 if news(a[0]) else 1)
    elif do == "mark" and a and a[0] in MADE: mark(a[0])
    elif do == "same" and a and a[0] in MADE: sys.exit(0 if same(a[0]) else 1)
    else: print(__doc__)
