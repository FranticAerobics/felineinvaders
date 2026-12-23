"""Step 8: the flat files of the page, all taken from the page itself with the Chrome on this machine: the still picture of the logo (what is there first, and what stays for people who asked for less motion), the card for shared links, the two PNG icons.
  python stills.py"""
import base64, functools, http.server, io, os, sys, threading, time
from PIL import Image
from place import KIT, SITE
sys.path.insert(0, os.path.join(KIT, "scripts")); import shot


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start(); URL = f"http://127.0.0.1:{srv.server_port}/index.html"
STOP = "window._r=window.requestAnimationFrame;window.requestAnimationFrame=f=>window._stop?0:_r(f)"                       # so that the clock of the page can be held
POSE = "const s=structuredClone(logo.L.still);s.turn=%s;s.nod=%s;"
small = lambda im, n: im.convert("RGBa").resize((n, n), Image.LANCZOS).convert("RGBA")
save = lambda im, name, **k: (im.save(os.path.join(SITE, name), **k), print(f"{name:16}{os.path.getsize(os.path.join(SITE, name)):8} bytes"))
P = shot.Page(True)
try:
    P("Page.addScriptToEvaluateOnNewDocument", source=STOP); P.size(1200, 630, 2); P.open(URL, 2); P.js("window._stop=1"); P.idle(time.time() + .4)
    d = P.js("(()=>{const c=document.querySelector('canvas');c.width=c.height=2320;logo.L.sharp=1.5;" + POSE % (0, 0) + "logo.L.draw(s);const d=c.toDataURL('image/png');logo.size();return d})()"); im = Image.open(io.BytesIO(base64.b64decode(d.split(",")[1]))).convert("RGBA")
    # each cat alone, from the feelers down to where a sign in front of it begins
    cats = {}
    for k, t in (("lime", .2), ("cyan", -.2)): d = P.js("(()=>{const c=document.querySelector('canvas'),D=logo.L.data,all=D.parts;c.width=c.height=2320;logo.L.sharp=1.5;D.parts=all.filter(p=>p.side=='%s');" % k + POSE % (t, .03) + "logo.L.draw(s);D.parts=all;const d=c.toDataURL('image/png');logo.size();return d})()"); cats[k] = Image.open(io.BytesIO(base64.b64decode(d.split(",")[1]))).convert("RGBA")
    P.js("(()=>{const e=document.createElement('style');e.textContent=':root{--u:.618px!important;--wide:1.02!important}main{padding:0!important}p,.go{display:none!important}';document.head.append(e)})()"); P.idle(time.time() + .6)
    P.js("(()=>{" + POSE % (-.2, .03) + "const [a,b]=logo.L.draw(logo.L.still),[x,y]=logo.L.draw(s);document.querySelector('.beam').style.transform=`translate(${(x-a)*.618}px,${(b-y)*.618}px) skewX(1.4deg)`})()"); P.idle(time.time() + .4); P.shot("card.png")
    P.size(512, 512, 2); P("Emulation.setDefaultBackgroundColorOverride", color=dict(r=0, g=0, b=0, a=0)); P.open(URL.replace("index.html", "icon.svg"), .6); P.shot("icon.png"); print(*P.logs)
finally: P.close(); srv.shutdown()
save(small(im, 1160), "logo-1160.webp", quality=86, method=6, alpha_quality=92); save(small(im, 640), "logo-640.webp", quality=84, method=6, alpha_quality=92)
for k, c in cats.items(): x0, y0, x1, _ = c.getbbox(); c = c.crop((x0 - 4, y0 - 4, x1 + 4, round((640 - 488) * 2 + 1160))); w = 620; save(c.convert("RGBa").resize((w, round(c.height * w / c.width)), Image.LANCZOS).convert("RGBA"), f"cat-{k}.webp", quality=84, method=6, alpha_quality=92); print(" " * 16, w, "x", round(c.height * w / c.width))
save(Image.open("card.png").convert("RGB").resize((1200, 630), Image.LANCZOS), "card.jpg", quality=88, subsampling=0, optimize=True, progressive=True)
i = Image.open("icon.png").convert("RGBA"); save(small(i, 48), "icon-48.png", optimize=True); b = Image.new("RGB", i.size); b.paste(i, (0, 0), i); save(b.resize((180, 180), Image.LANCZOS), "icon-180.png", optimize=True)
