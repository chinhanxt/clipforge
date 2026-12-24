"""Several accounts for every AI. Each sign-in lives in its own folder, so accounts never overwrite each other
or the one the machine uses.

An account id is "" (whoever is signed in on this machine), "@name" (a profile folder found on this machine) or "a_..."
(added here, in data/secrets/ai/<ai>/<id>/). Signing in runs the AI's own login command in a hidden terminal; the web
page shows its link and passes the code back. ClipForge never sees a password.
"""
import base64
import fcntl
import json
import os
import re
import select
import shutil
import struct
import subprocess
import termios
import threading
import time
import uuid
from pathlib import Path

from .config import CLAUDE_BIN, SECRETS

HOME, ROOT = Path.home(), SECRETS / "ai"
KINDS = {
    "claude": {"home": "CLAUDE_CONFIG_DIR", "bin": CLAUDE_BIN, "login": [CLAUDE_BIN, "auth", "login"], "file": ".credentials.json", "key": "ANTHROPIC_API_KEY", "paste": True,
               "machine": Path(os.environ.get("CLAUDE_CONFIG_DIR") or HOME / ".claude"), "found": Path(os.environ.get("CLIPFORGE_CLAUDE_PROFILES") or HOME / ".claude_profiles"), "keys": "https://platform.claude.com/settings/keys"},
    "codex": {"home": "CODEX_HOME", "bin": "codex", "login": ["codex", "login", "--device-auth"], "file": "auth.json", "key": None, "paste": False,
              "machine": Path(os.environ.get("CODEX_HOME") or HOME / ".codex"), "found": HOME / ".codex_profiles", "keys": "https://platform.openai.com/api-keys"},
    "gemini": {"home": "GEMINI_CLI_HOME", "bin": "gemini", "login": ["gemini", "--skip-trust"], "file": ".gemini/oauth_creds.json", "key": "GEMINI_API_KEY", "paste": True,
               "machine": HOME, "found": None, "keys": "https://aistudio.google.com/apikey"},
    "grok": {"home": "GROK_HOME", "bin": "grok", "login": ["grok", "login", "--device-auth"], "file": "auth.json", "key": "XAI_API_KEY", "paste": False,
             "machine": Path(os.environ.get("GROK_HOME") or HOME / ".grok"), "found": None, "keys": "https://console.x.ai"},
}
LINK = re.compile(r"https://(?:claude\.ai|claude\.com|platform\.claude\.com|console\.anthropic\.com|auth\.openai\.com|accounts\.google\.com|accounts\.x\.ai|auth\.x\.ai)/[^\s\x07\x1b\"'│]+")
CODE = re.compile(r"\b[A-Z0-9]{4}-[A-Z0-9]{4,6}\b")
ESC = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b[@-Z\\-_=>]")
LASTS = 900
_open, _lock = {}, threading.Lock()


class LoginError(RuntimeError):
    pass


# ---------- accounts on disk ----------
def folder(pid, aid):
    k = KINDS.get(pid)
    if aid.startswith("@") and k and k["found"]:
        d = (k["found"] / aid[1:]).resolve()
        return d if d.parent == k["found"].resolve() else None
    if re.fullmatch(r"a_[0-9a-f]{8}", aid):
        return ROOT / pid / aid
    return k["machine"] if k and not aid else None


def meta(pid, aid):
    try:
        return json.loads((ROOT / pid / aid / "clipforge.json").read_text(encoding="utf-8")) if aid.startswith("a_") else {}
    except (OSError, ValueError):
        return {}


def key_of(pid, aid):
    f = ROOT / pid / aid / "key"
    return f.read_text(encoding="utf-8").strip() if aid.startswith("a_") and f.exists() else ""


def _signed_in(pid, aid):
    d = folder(pid, aid)
    return bool(d and (key_of(pid, aid) or pid in KINDS and (d / KINDS[pid]["file"]).exists() or pid == "openai" and meta(pid, aid)))


def who(pid, d):
    """The email an account belongs to, read from what the AI's own command keeps next to its login."""
    try:
        if pid == "claude":
            f = d / ".claude.json"
            return json.loads((f if f.exists() else HOME / ".claude.json").read_text(encoding="utf-8"))["oauthAccount"]["emailAddress"]
        if pid == "gemini":
            return json.loads((d / ".gemini/google_accounts.json").read_text(encoding="utf-8")).get("active") or ""
        text = (d / "auth.json").read_text(encoding="utf-8")
        if pid == "codex":
            body = json.loads(text)["tokens"]["id_token"].split(".")[1]
            return json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))).get("email", "")
        m = re.search(r'"email"\s*:\s*"([^"@\s]+@[^"\s]+)"', text)
        return m[1] if m else ""
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return ""


def accounts(pid):
    """[{id, name, note, mine}], the machine's own sign-in first."""
    out, k = [], KINDS.get(pid)
    if k:
        if _signed_in(pid, ""):
            out.append({"id": "", "name": who(pid, k["machine"]) or "Đang đăng nhập", "note": "Tài khoản của máy", "mine": False})
        if k["found"] and k["found"].is_dir():
            for d in sorted(k["found"].iterdir()):
                if d.is_dir() and _signed_in(pid, "@" + d.name):
                    out.append({"id": "@" + d.name, "name": who(pid, d) or d.name, "note": f"Hồ sơ {d.name}", "mine": False})
    mine = [d.name for d in (ROOT / pid).iterdir() if _signed_in(pid, d.name)] if (ROOT / pid).is_dir() else []
    for aid in sorted(mine, key=lambda a: meta(pid, a).get("added", 0)):
        m = meta(pid, aid)
        out.append({"id": aid, "name": m.get("name") or "Tài khoản", "note": m.get("note") or ("Khoá API" if key_of(pid, aid) else "Đăng nhập tại ClipForge"), "mine": True})
    return out


def env(pid, aid):
    """The environment that makes an AI's command use this account and nothing of the session ClipForge was started from."""
    drop = ("CLAUDE", "ANTHROPIC", "CODEX_", "GEMINI_", "GROK_", "XAI_")
    e = {k: v for k, v in os.environ.items() if not k.startswith(drop)}
    k, d = KINDS[pid], folder(pid, aid)
    if aid or os.environ.get(k["home"]):
        e[k["home"]] = str(d)
    if key_of(pid, aid):
        if k["key"]:
            e[k["key"]] = key_of(pid, aid)
        if pid == "gemini":
            e["GEMINI_DEFAULT_AUTH_TYPE"] = "gemini-api-key"
    elif pid == "gemini":
        e["GOOGLE_GENAI_USE_GCA"] = "true"
    return e


def _new(pid):
    d = ROOT / pid / f"a_{uuid.uuid4().hex[:8]}"
    d.mkdir(parents=True, mode=0o700)
    os.chmod(ROOT, 0o700)
    return d


def _describe(d, **m):
    (d / "clipforge.json").write_text(json.dumps({"added": time.time(), **m}, ensure_ascii=False), encoding="utf-8")


def add_key(pid, key, name="", base_url="", model=""):
    key = key.strip()
    if pid == "openai":
        if not re.match(r"https?://", base_url) or not model.strip():
            raise LoginError("Cần địa chỉ máy chủ và tên model")
    elif pid not in KINDS:
        raise LoginError("AI này không dùng khoá API")
    elif len(key) < 12 or re.search(r"\s", key):
        raise LoginError("Khoá API không đúng dạng")
    d = _new(pid)
    if key:
        f = d / "key"
        f.touch(mode=0o600)
        f.write_text(key, encoding="utf-8")
    if pid == "codex":                                          # Codex wants the key inside its own login file
        r = subprocess.run(["codex", "login", "--with-api-key"], input=key, capture_output=True, text=True, timeout=30, env=env(pid, d.name))
        if r.returncode:
            shutil.rmtree(d, ignore_errors=True)
            raise LoginError("Codex không nhận khoá này")
    host = re.sub(r"^https?://|/.*$", "", base_url)
    _describe(d, name=name.strip()[:60] or (host if pid == "openai" else f"Khoá …{key[-4:]}"), **({"base_url": base_url.rstrip("/"), "model": model.strip(), "note": f"{model.strip()} · {host}"} if pid == "openai" else {}))
    return d.name


def remove(pid, aid):
    d = folder(pid, aid)
    if not aid.startswith("a_") or not d or not d.is_dir():
        raise LoginError("Chỉ gỡ được tài khoản thêm tại ClipForge")
    shutil.rmtree(d)


# ---------- signing in ----------
class Login:
    def __init__(self, pid):
        k = KINDS[pid]
        if not shutil.which(k["bin"]):
            raise LoginError("Lệnh của AI này chưa cài trên máy")
        self.id, self.pid, self.dir, self.k = uuid.uuid4().hex, pid, _new(pid), k
        self.url = self.code = self.error = ""
        self.state, self.text = "starting", ""
        if pid == "gemini":
            (self.dir / ".gemini").mkdir()
            (self.dir / ".gemini/settings.json").write_text('{"security": {"auth": {"selectedType": "oauth-personal"}}}')
        e = {a: b for a, b in env(pid, self.dir.name).items() if a not in ("DISPLAY", "WAYLAND_DISPLAY", "DBUS_SESSION_BUS_ADDRESS")}
        e.update(BROWSER="/bin/false", NO_BROWSER="true", TERM="xterm-256color", COLUMNS="2000", LINES="50")     # the page opens the link, on a click
        self.fd, side = os.openpty()
        fcntl.ioctl(side, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 2000, 0, 0))
        self.proc = subprocess.Popen(k["login"], stdin=side, stdout=side, stderr=side, cwd=self.dir, env=e, start_new_session=True)
        os.close(side)
        threading.Thread(target=self._watch, daemon=True).start()

    def _watch(self):
        t0, raw = time.time(), b""
        while self.state in ("starting", "waiting", "checking"):
            if select.select([self.fd], [], [], .4)[0]:
                try:
                    raw = (raw + os.read(self.fd, 65536))[-200_000:]
                except OSError:
                    self.proc.wait(5)
                self.text = ESC.sub("", raw.decode("utf-8", "replace"))
                if not self.url and (m := LINK.search(self.text)):
                    self.url = m[0]
                    self.state = "waiting"
                if not self.k["paste"] and (m := CODE.search(self.text)):
                    self.code = m[0]
            if (self.dir / self.k["file"]).exists() and (self.proc.poll() is not None or self.pid == "gemini"):
                self._done()
            elif self.proc.poll() is not None:
                self._fail("Đăng nhập không thành công. " + " ".join(self.text.split())[-160:])
            elif time.time() - t0 > LASTS or not self.url and time.time() - t0 > 45:
                self._fail("Hết giờ chờ đăng nhập")

    def _done(self):
        self.end()
        email = who(self.pid, self.dir)
        for a in accounts(self.pid):                              # signing in again replaces the older login of the same person
            if email and a["mine"] and a["name"] == email:
                self.replaced = a["id"]
        _describe(self.dir, name=email)
        self.state = "ok"

    def _fail(self, why):
        self.error, self.state = why, "error"
        self.end()
        shutil.rmtree(self.dir, ignore_errors=True)

    def end(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(4)
            except subprocess.TimeoutExpired:
                self.proc.kill()

    def paste(self, code):
        code = code.strip()
        if not code or len(code) > 2000 or re.search(r"[\x00-\x1f]", code):
            raise LoginError("Mã không đúng dạng")
        os.write(self.fd, code.encode())
        time.sleep(.3)                                            # as a person would: the text, then Enter
        os.write(self.fd, b"\r")
        self.state = "checking"

    replaced = ""

    def view(self):
        return {"id": self.id, "provider": self.pid, "state": self.state, "url": self.url, "code": self.code, "paste": self.k["paste"], "error": self.error, "account": self.dir.name if self.state == "ok" else ""}


def start(pid):
    if pid not in KINDS:
        raise LoginError("AI này không có đăng nhập")
    with _lock:
        for x in list(_open.values()):                            # one sign-in at a time per AI
            if x.pid == pid and x.state not in ("ok", "error"):
                x._fail("Đã huỷ")
        x = Login(pid)
        _open[x.id] = x
    return x


def get(lid):
    if lid not in _open:
        raise LoginError("Phiên đăng nhập đã hết hạn")
    return _open[lid]


def cancel(lid):
    x = _open.pop(lid, None)
    if x and x.state not in ("ok", "error"):
        x._fail("Đã huỷ")
