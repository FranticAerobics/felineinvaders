"""Photograph a page with the Chrome on this machine, nothing to install.
python3 shot.py <url> <out.png|-> [--w 1280] [--h 900] [--to "css"] [--wait 1500] [--js "code"] [--dpr 1] [--mobile] [--full] [--gl] [--save key=file ...]"""
import argparse, base64, json, os, pathlib, shutil, socket, struct, subprocess, sys, tempfile, time, urllib.request
CHROME = next((c for c in (os.environ.get("CHROME"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe", shutil.which("google-chrome"), shutil.which("chromium")) if c and os.path.exists(c)), "")
CARD = {"darwin": "metal", "win32": "d3d11"}.get(sys.platform, "gl")
class Page:
    def __init__(self, gl=False, extra=()):
        self.dir = tempfile.mkdtemp(prefix="shot-"); flags = ["--use-angle=" + CARD, "--ignore-gpu-blocklist"] if gl else ["--disable-gpu"]
        self.p = subprocess.Popen([CHROME, "--headless=new", "--hide-scrollbars", "--no-first-run", "--remote-debugging-port=0", "--remote-allow-origins=*", "--allow-file-access-from-files", "--user-data-dir=" + self.dir, *flags, *extra, "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        f = os.path.join(self.dir, "DevToolsActivePort")
        for _ in range(150):
            time.sleep(.1)
            if os.path.exists(f) and open(f).read().strip(): break
        port = int(open(f).read().split("\n")[0]); t = [x for x in json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json")) if x["type"] == "page"][0]; path = t["webSocketDebuggerUrl"].split(str(port), 1)[1]
        self.s = socket.create_connection(("127.0.0.1", port)); self.s.sendall(f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
        self.b = b""
        while b"\r\n\r\n" not in self.b: self.b += self.s.recv(4096)
        self.b = self.b.split(b"\r\n\r\n", 1)[1]; self.n = 0; self.logs = []; self("Page.enable"); self("Runtime.enable")
    def need(self, n):
        while len(self.b) < n:
            d = self.s.recv(1 << 20)
            if not d: raise SystemExit("Chrome closed")
            self.b += d
        o, self.b = self.b[:n], self.b[n:]; return o
    def recv(self):
        data = b""
        while True:
            a, l = self.need(2); l &= 127; l = struct.unpack(">H", self.need(2))[0] if l == 126 else struct.unpack(">Q", self.need(8))[0] if l == 127 else l; data += self.need(l)
            if a & 128: return data
    def __call__(self, method, timeout=300, **params):
        self.n += 1; m = json.dumps(dict(id=self.n, method=method, params=params)).encode(); k = os.urandom(4); L = len(m); h = bytes([129]) + (bytes([128 | L]) if L < 126 else bytes([254]) + struct.pack(">H", L) if L < 65536 else bytes([255]) + struct.pack(">Q", L)); self.s.sendall(h + k + bytes(c ^ k[i & 3] for i, c in enumerate(m))); self.s.settimeout(timeout)
        while True:
            d = json.loads(self.recv())
            if d.get("method") == "Runtime.consoleAPICalled": self.logs.append(" ".join(str(x.get("value", x.get("description"))) for x in d["params"]["args"]))
            if d.get("method") == "Runtime.exceptionThrown": e = d["params"]["exceptionDetails"]; self.logs.append("ERROR " + str(e.get("exception", {}).get("description") or e.get("text")))
            if d.get("id") == self.n: return d.get("result", d)
    def js(self, code):
        r = self("Runtime.evaluate", expression=code, awaitPromise=True, returnByValue=True)
        if r.get("exceptionDetails"): self.logs.append("ERROR " + str(r["exceptionDetails"].get("exception", {}).get("description")))
        return r.get("result", {}).get("value")
    def size(self, w, h, dpr=1, mobile=False): self("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=dpr, mobile=mobile); self("Emulation.setTouchEmulationEnabled", enabled=mobile)
    def open(self, url, wait=1.5): self("Page.navigate", url=url); end = time.time() + wait; self.idle(end)
    def idle(self, end):
        while time.time() < end: self("Runtime.evaluate", expression="1"); time.sleep(.1)
    def shot(self, out, full=False, clip=None):
        p = dict(format="png")
        if full: m = self("Page.getLayoutMetrics")["cssContentSize"]; clip = (0, 0, m["width"], m["height"])
        if clip: p.update(captureBeyondViewport=True, clip=dict(x=clip[0], y=clip[1], width=clip[2], height=clip[3], scale=1))
        open(out, "wb").write(base64.b64decode(self("Page.captureScreenshot", **p)["data"]))
    def close(self):
        self.s.close(); self.p.terminate()
        try: self.p.wait(5)
        except Exception: self.p.kill()
        shutil.rmtree(self.dir, ignore_errors=True)
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("url"); a.add_argument("out"); a.add_argument("--w", type=int, default=1280); a.add_argument("--h", type=int, default=900); a.add_argument("--dpr", type=float, default=1); a.add_argument("--wait", type=float, default=1500); a.add_argument("--to"); a.add_argument("--js"); a.add_argument("--mobile", action="store_true"); a.add_argument("--full", action="store_true"); a.add_argument("--gl", action="store_true"); a = a.parse_args()
    P = Page(a.gl)
    try:
        P.size(a.w, a.h, a.dpr, a.mobile); P.open(a.url if "://" in a.url else pathlib.Path(a.url).absolute().as_uri(), a.wait / 1000)
        if a.to: P.js("(()=>{const e=document.querySelector(%s); if(e) e.scrollIntoView({block:'center',behavior:'instant'})})()" % json.dumps(a.to)); P.idle(time.time() + 1.5)
        if a.js:
            v = P.js(a.js); P.idle(time.time() + .4)
            if v is not None: print(v if isinstance(v, str) else json.dumps(v))
        if a.out != "-": P.shot(a.out, a.full)
        if P.logs: print("\n".join(P.logs[:20]))
    finally: P.close()
