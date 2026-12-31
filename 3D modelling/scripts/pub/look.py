# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Walks through the browser version and photographs it, so that somebody can look before it goes out.

    python look.py [out folder] [rooms] [widths] [spots 24 7]      without a word: rooms and widths
        rooms     every room from where the map puts you: rooms.jpg
        widths    the door, the room and the map in six window widths, phone to desktop: widths.jpg
        spots     so many random places where one can stand, looking anywhere (the second number shuffles them): spots-1.jpg ... This finds what no planned view shows: holes, dark cloth, torn things
        at room,x,y,z,yaw,pitch     one place: at-room.png
"""
import array, base64, functools, gzip, http.server, json, os, random, sys, threading, time
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..")); import shot
WALK = os.path.normpath(os.path.join(HERE, "../../models/pub/walk")); ROOMS = "street bar back hall kitchen toilets workshop beer corridor miko theirs attic".split()


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


def door(): return P.js("document.getElementById('how')?.textContent") == "The door is open"


def come_in(w, h, dpr=1, phone=False):
    P.size(w, h, dpr, phone); P.open(f"{URL}?{w}", 2); end = time.time() + 90
    while not door() and time.time() < end: time.sleep(.3)
    if not door(): print("The door does not open:", P.logs[:5])


def go_in(): P.js("pub.open()"); P.idle(time.time() + 1.5)


def everything():
    n = P.js("fetch('rooms.json').then(q=>q.json()).then(q=>new Set(q.map(r=>r.room)).size)"); end = time.time() + 120
    while time.time() < end and P.js("Object.values(pub.loaded).filter(q=>q.done).length") < n: time.sleep(.5)


def places():
    """Where one can stand indoors, from the page's own list."""
    b = base64.b64decode(json.load(open(os.path.join(WALK, "ways.shape.json")))); b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b; q = array.array("h", b); return [(q[i] * .07, q[i + 1] * .07, q[i + 2] / 1000) for i in range(0, len(q), 3) if q[i + 1] * .07 > -1.2 and q[i] * .07 < 11.2]


def stand(x, y, z, yaw, pitch): P.js(f"Object.assign(pub.me,{{x:{x},y:{y},z:{z},foot:{z},yaw:{yaw}*Math.PI/180,pitch:{pitch}*Math.PI/180}})"); P.idle(time.time() + 1)


def sheet(names, out, w, h, cols):
    s = Image.new("RGB", (w * cols, h * -(-len(names) // cols)), (90, 90, 90))
    for i, n in enumerate(names): im = Image.open(os.path.join(OUT, n + ".png")).convert("RGB"); im.thumbnail((w - 6, h - 6)); ImageDraw.Draw(im).text((8, im.height - 16), n, fill=(255, 90, 80)); s.paste(im, (i % cols * w, i // cols * h))
    s.save(os.path.join(OUT, out), quality=90); print(os.path.join(OUT, out))


if __name__ == "__main__":
    a = sys.argv[1:]; OUT = a.pop(0) if a and a[0] not in ("rooms", "widths", "spots", "at") else os.path.join(HERE, "../../models/pub/raw/look"); OUT = os.path.normpath(OUT); a = a or ["rooms", "widths"]; os.makedirs(OUT, exist_ok=True)
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=WALK)); threading.Thread(target=s.serve_forever, daemon=True).start(); URL = f"http://127.0.0.1:{s.server_port}/index.html"; P = shot.Page(gl=True, extra=("--autoplay-policy=no-user-gesture-required",))
    pic = lambda n: P.shot(os.path.join(OUT, n + ".png"))
    try:
        while a:
            do = a.pop(0)
            if do == "widths":
                names = []
                for w, h in ((360, 740), (430, 932), (650, 900), (768, 1024), (1024, 768), (1440, 900)):
                    come_in(w, h, 2 if w < 700 else 1, w < 700); pic(f"{w}-door"); go_in(); P.idle(time.time() + 1.5); pic(f"{w}-in"); P.js("document.getElementById('map').click()"); P.idle(time.time() + .8); pic(f"{w}-map"); names += [f"{w}-{q}" for q in ("door", "in", "map")]
                sheet(names, "widths.jpg", 330, 460, 6); continue
            come_in(1200, 750); go_in(); everything(); P.js("document.getElementById('hint').style.display='none'")
            if do == "rooms":
                for r in ROOMS: P.js(f"pub.go('{r}')"); P.idle(time.time() + 1.6); pic(r)
                sheet(ROOMS, "rooms.jpg", 660, 414, 3)
            elif do == "at":
                r, *q = a.pop(0).split(","); P.js(f"pub.go('{r}')"); P.idle(time.time() + 1); q and stand(*q); pic("at-" + r); print(os.path.join(OUT, f"at-{r}.png"))
            elif do == "spots":
                n, seed = (int(a.pop(0)) if a and a[0].isdigit() else d for d in (24, 7)); r = random.Random(seed); cells = places(); floors = [[c for c in cells if lo <= c[2] < hi] for lo, hi in ((-4, -1), (-.3, .5), (3, 3.6), (6, 7))]
                for k in range(n): x, y, z = r.choice(floors[k % 4 if k % 8 < 4 else 1]); yaw, pitch = r.uniform(0, 360), r.uniform(-25, 20); stand(x, y, z, yaw, pitch); pic(f"spot-{k:02d}"); print(f"spot-{k:02d}  at {x:.2f},{y:.2f},{z:.2f},{yaw:.0f},{pitch:.0f}")
                for k in range(0, n, 12): sheet([f"spot-{i:02d}" for i in range(k, min(n, k + 12))], f"spots-{k // 12 + 1}.jpg", 660, 414, 3)
        if P.logs: print("The page said:", *P.logs[:8], sep="\n")
    finally: P.close(); s.shutdown()
