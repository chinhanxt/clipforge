"""Draws the graphics of a compiled composition with headless Chrome and hands out raw RGBA frames.

Chrome is driven over --remote-debugging-pipe (no port, no extra dependency). Each page draws the Stage into a canvas
(drawElementImage) and posts pixels to a small local server; frames that equal their predecessor are never drawn.
Chrome builds without that API fall back to screenshots: same pixels, about three times slower.
"""
import base64
import fcntl
import json
import os
import shutil
import subprocess
import tempfile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np

from ..config import DATA, ROOT

PAGES = int(os.environ.get("CLIPFORGE_PAGES", "4"))
WINDOW = 18                       # frames that may wait in memory (about 8 MB each)
SERVED = ("engine", "blocks", "styles")
EXTRA = os.environ.get("CLIPFORGE_CHROME_FLAGS", "").split()


class StageError(RuntimeError):
    pass


def chrome_path():
    env = os.environ.get("CLIPFORGE_CHROME")
    if env:
        return env
    cache = Path(os.environ.get("PLAYWRIGHT_BROWSERS_PATH", Path.home() / ".cache/ms-playwright"))
    found = sorted(cache.glob("chromium_headless_shell-*/*/*headless*shell*"), key=lambda p: int(p.parts[-3].rsplit("-", 1)[1]))
    found = [p for p in found if p.is_file()]
    exe = str(found[-1]) if found else shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chrome")
    if not exe:
        raise StageError("Không thấy Chrome. Chạy: playwright install chromium-headless-shell")
    return exe


def _pipe():
    """A pipe whose ends are numbered 10 and up, clear of the 3 and 4 Chrome wants."""
    ends = os.pipe()
    high = [fcntl.fcntl(fd, fcntl.F_DUPFD_CLOEXEC, 10) for fd in ends]
    for fd in ends:
        os.close(fd)
    return high


class Chrome:
    """Minimal DevTools client over two pipes."""

    def __init__(self):
        self.profile = tempfile.mkdtemp(prefix="cfchrome-")
        r1, self.w = _pipe()
        self.r, w2 = _pipe()
        exe = chrome_path()
        flags = ["--remote-debugging-pipe", "--no-sandbox", "--hide-scrollbars", "--no-first-run", "--mute-audio", "--disable-extensions",
                 "--disable-gpu-vsync", "--disable-frame-rate-limit", "--disable-background-timer-throttling", "--disable-renderer-backgrounding",
                 "--disable-backgrounding-occluded-windows", "--force-color-profile=srgb", "--font-render-hinting=none",
                 "--enable-blink-features=CanvasDrawElement", f"--user-data-dir={self.profile}", *EXTRA]
        if "headless" not in Path(exe).name:
            flags.append("--headless=new")
        self.proc = subprocess.Popen(["bash", "-c", f'exec 3<&{r1} 4>&{w2}; exec "$@"', "chrome", exe, *flags, "about:blank"],
                                     pass_fds=(r1, w2), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.close(r1)
        os.close(w2)
        self.buf, self.n, self.done = b"", 0, {}

    def send(self, method, params=None, sid=None):
        self.n += 1
        msg = {"id": self.n, "method": method, "params": params or {}}
        if sid:
            msg["sessionId"] = sid
        data = json.dumps(msg).encode() + b"\0"
        while data:
            data = data[os.write(self.w, data):]
        return self.n

    def wait(self, i):
        while i not in self.done:
            while b"\0" not in self.buf:
                d = os.read(self.r, 1 << 20)
                if not d:
                    raise StageError("Chrome dừng giữa chừng")
                self.buf += d
            m, _, self.buf = self.buf.partition(b"\0")
            m = json.loads(m)
            if "id" in m:
                self.done[m["id"]] = m
        m = self.done.pop(i)
        if "error" in m:
            raise StageError(str(m["error"]))
        return m["result"]

    def call(self, method, params=None, sid=None):
        return self.wait(self.send(method, params, sid))

    def page(self, url, w, h):
        tid = self.call("Target.createTarget", {"url": "about:blank", "width": w, "height": h})["targetId"]
        sid = self.call("Target.attachToTarget", {"targetId": tid, "flatten": True})["sessionId"]
        self.call("Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": 1, "mobile": False}, sid)
        self.call("Emulation.setDefaultBackgroundColorOverride", {"color": {"r": 0, "g": 0, "b": 0, "a": 0}}, sid)
        self.call("Page.navigate", {"url": url}, sid)
        return sid

    def eval_id(self, sid, js):
        return self.send("Runtime.evaluate", {"expression": js, "awaitPromise": True, "returnByValue": True}, sid)

    def value(self, i):
        r = self.wait(i)
        if "exceptionDetails" in r:
            e = r["exceptionDetails"]
            raise StageError((e.get("exception") or {}).get("description") or e.get("text", "lỗi JS"))
        return r["result"].get("value")

    def eval(self, sid, js):
        return self.value(self.eval_id(sid, js))

    def close(self):
        self.proc.kill()
        self.proc.wait()
        for fd in (self.r, self.w):
            os.close(fd)
        shutil.rmtree(self.profile, ignore_errors=True)


class _Server(ThreadingHTTPServer):
    """Serves engine/, blocks/, styles/ and the composition; collects posted frames."""
    daemon_threads = True

    def __init__(self, comp):
        super().__init__(("127.0.0.1", 0), _Handler)
        self.media = [str(m) for m in comp.get("media") or []]
        self.comp = json.dumps({**comp, "media": [f"/media/{i}" for i in range(len(self.media))]}, ensure_ascii=False).encode()
        self.frames, self.order, self.next, self.stop = {}, {}, 0, False
        self.cv = threading.Condition()
        self.url = f"http://127.0.0.1:{self.server_port}"
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def put(self, i, data):
        with self.cv:
            self.cv.wait_for(lambda: self.stop or self.order.get(i, 0) < self.next + WINDOW)
            if self.stop:
                return False
            self.frames[i] = data
            self.cv.notify_all()
        return True

    def take(self, i, n, alive):
        with self.cv:
            while i not in self.frames:
                if not self.cv.wait(10):
                    alive()
            self.next = n + 1
            self.cv.notify_all()
            return self.frames.pop(i)

    def close(self):
        with self.cv:
            self.stop = True
            self.cv.notify_all()
        self.shutdown()
        self.server_close()


class _Handler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".woff2": "font/woff2"}

    def translate_path(self, path):
        rel = path.split("?")[0].lstrip("/")
        if rel.startswith("media/"):
            n = rel[6:]
            return self.server.media[int(n)] if n.isdigit() and int(n) < len(self.server.media) else str(ROOT / "404")
        for base in (DATA.resolve(), ROOT):                                # the owner's own templates first
            p, top = (base / rel).resolve(), rel.split("/")[0]
            if top in SERVED and p.is_relative_to(base / top) and p.is_file():
                return str(p)
        return str(ROOT / "404")

    def do_GET(self):
        if self.path == "/comp.json":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(self.server.comp)))
            self.end_headers()
            self.wfile.write(self.server.comp)
        else:
            super().do_GET()

    def do_POST(self):
        n = int(self.headers["Content-Length"])
        data = self.rfile.read(n)
        ok = self.server.put(int(self.path.rsplit("/", 1)[1]), data)
        self.send_response(204 if ok else 409)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *a):
        pass


class Overlay:
    """with Overlay(comp) as o: o.area, o.frames(), o.still(t)"""

    def __init__(self, comp, pages=PAGES):
        self.comp, self.n = comp, max(1, round(comp["dur"] * comp["fps"]))
        self.server = _Server(comp)
        self.chrome = None
        try:
            self.chrome = Chrome()
            pages = max(1, min(pages, 1 + self.n // 60))
            self.sids = [self.chrome.page(f"{self.server.url}/engine/render.html", comp["w"], comp["h"]) for _ in range(pages)]
            boot = [self.chrome.eval_id(s, "(async()=>{for(let i=0;i<200&&!window.cf;i++)await new Promise(r=>setTimeout(r,25));"
                                           "return cf.boot('/comp.json')})()") for s in self.sids]
            self.plan = [self.chrome.value(i) for i in boot][0]
            self.server.order = {f: n for n, (f, _) in enumerate(self.plan["plan"])}
        except BaseException:
            self.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()

    def close(self):
        self.server.close()
        if self.chrome:
            self.chrome.close()
            self.chrome = None

    def frames(self):
        """Every frame of the clip in order, as one H x W x 4 RGBA array that is updated in place (self.changed = where)."""
        plan, w, h = self.plan["plan"], self.comp["w"], self.comp["h"]
        cur = np.zeros((h, w, 4), np.uint8)
        jobs = []
        if self.plan["fast"]:
            k = len(self.sids)
            jobs = [self.chrome.eval_id(s, f"cf.shoot({json.dumps(plan[j::k])},'/frame')") for j, s in enumerate(self.sids) if plan[j::k]]

        def alive():
            if self.chrome is None or self.chrome.proc.poll() is not None:
                raise StageError("Chrome dừng giữa chừng")
        rects = dict((f, r) for f, r in plan)
        for i in range(self.n):
            if i in rects:
                if jobs:
                    data, at = np.frombuffer(self.server.take(i, self.server.order[i], alive), np.uint8), 0
                    for x, y, rw, rh in rects[i]:
                        cur[y:y + rh, x:x + rw] = data[at:at + rw * rh * 4].reshape(rh, rw, 4)
                        at += rw * rh * 4
                else:
                    cur[:] = self.still(i / self.comp["fps"])
            self.changed = rects.get(i, ())
            yield cur
        for j in jobs:
            self.chrome.value(j)

    def still(self, t):
        """RGBA array of the graphics at time t."""
        import cv2
        sid = self.sids[0]
        if self.plan["fast"]:
            d = self.chrome.eval(sid, f"cf.png({t})")
        else:
            self.chrome.eval(sid, f"cf.at({t})")
            d = self.chrome.call("Page.captureScreenshot", {"format": "png", "optimizeForSpeed": True}, sid)["data"]
        im = cv2.imdecode(np.frombuffer(base64.b64decode(d), np.uint8), cv2.IMREAD_UNCHANGED)
        return cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)

    def boxes(self, t):
        return self.chrome.eval(self.sids[0], f"cf.at({t})")
