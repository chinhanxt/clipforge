"""ClipForge's own Antigravity (agy) accounts.

Login mirrors `agyxt add`: Google OAuth with PKCE, the user pastes back the callback URL
(the redirect goes to antigravity.google, not to this machine). Accounts live in
data/secrets/agy_accounts.json (0600), never in agyxt's list.

agy is run with CLOUD_CODE_URL pointing at a ClipForge-owned proxy (127.0.0.1:AGY_PROXY_PORT) built from
agyxt's proxy module, fed with ClipForge's accounts only. agyxt's failover normally rewrites the machine's
global agy/IDE login (sync_active_account_background); that hook is switched off inside this process.
"""
import json
import os
import re
import secrets
import socket
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from .config import AGY_PROXY_PORT, AGY_SWITCHER, SECRETS

ACCOUNTS = SECRETS / "agy_accounts.json"
_pending = {}          # state -> (pkce verifier, created)
_proxy = {"server": None}
_lock = threading.Lock()


class AccountError(RuntimeError):
    pass


def _mods():
    if str(AGY_SWITCHER) not in sys.path:
        sys.path.insert(0, str(AGY_SWITCHER))
    try:
        import proxy  # noqa: PLC0415 - agyxt's proxy module
        import switcher  # noqa: PLC0415 - agyxt's OAuth constants and helpers
    except ImportError as e:
        raise AccountError(f"Không tìm thấy agyxt ở {AGY_SWITCHER}") from e
    proxy.sync_active_account_background = lambda account: None   # never touch the machine's global login
    proxy.notify_switch = lambda email: None
    return switcher, proxy


def _load():
    try:
        return json.loads(ACCOUNTS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _save(accs):
    ACCOUNTS.parent.mkdir(parents=True, exist_ok=True)
    ACCOUNTS.write_text(json.dumps(accs, indent=2), encoding="utf-8")
    os.chmod(ACCOUNTS, 0o600)


def accounts():
    return [{"email": a["email"], "added": a.get("addedAt", 0) / 1000, "kind": a.get("kind", "oauth")} for a in _load()]


# ---------- agy's own login (keyring), pinned to one email ----------
def agy_login():
    """The account agy CLI itself is signed in with: {"email", "access_token"} or None.
    New agy keeps it in the keyring item service=gemini / username=antigravity-unified."""
    try:
        import dbus  # noqa: PLC0415
        bus = dbus.SessionBus()
        svc = dbus.Interface(bus.get_object("org.freedesktop.secrets", "/org/freedesktop/secrets"),
                             "org.freedesktop.Secret.Service")
        _, sess = svc.OpenSession("plain", dbus.String("", variant_level=1))
        found, _ = svc.SearchItems({"service": "gemini", "username": "antigravity-unified"})
        if not found:
            return None
        item = dbus.Interface(bus.get_object("org.freedesktop.secrets", found[0]), "org.freedesktop.Secret.Item")
        data = json.loads(bytes(item.GetSecret(sess)[2]).decode("utf-8", "ignore"))
        return {"email": data.get("id_token_email", ""), "access_token": (data.get("token") or {}).get("access_token", "")}
    except Exception:  # noqa: BLE001 - no keyring / not signed in
        return None


def pin_agy_login(email):
    """Use agy's own sign-in for ClipForge, but only while agy is signed in as `email`."""
    cur = agy_login()
    if not cur or cur["email"] != email:
        raise AccountError(f"Antigravity đang đăng nhập {cur['email'] if cur else 'không ai'}, không phải {email}")
    with _lock:
        accs = [a for a in _load() if a.get("email") != email]
        accs.append({"id": email, "email": email, "kind": "agy_login", "addedAt": int(time.time() * 1000)})
        _save(accs)


def start_login():
    sw, _ = _mods()
    verifier, challenge = sw.generate_pkce()
    state = secrets.token_hex(16)
    _pending[state] = (verifier, time.time())
    params = urllib.parse.urlencode({
        "access_type": "offline", "client_id": sw.CLIENT_ID, "code_challenge": challenge, "code_challenge_method": "S256",
        "prompt": "consent", "redirect_uri": sw.REDIRECT_URI, "response_type": "code", "scope": sw.OAUTH_SCOPES, "state": state})
    return {"url": f"https://accounts.google.com/o/oauth2/auth?{params}", "state": state}


def finish_login(pasted, state=None):
    """pasted: the whole callback URL (or just the code). -> email."""
    sw, _ = _mods()
    text = (pasted or "").strip()
    qs = urllib.parse.parse_qs(urllib.parse.urlparse(text).query) if "://" in text else {}
    code = (qs.get("code") or [None])[0] or (re.search(r"code=([^&\s]+)", text).group(1) if "code=" in text else text)
    state = (qs.get("state") or [state])[0] or state
    if not code:
        raise AccountError("Không thấy mã code trong URL đã dán")
    pend = _pending.get(state) if state else (max(_pending.values(), key=lambda v: v[1]) if _pending else None)
    if not pend:
        raise AccountError("Phiên đăng nhập đã hết hạn, bấm Thêm tài khoản lại")
    body = urllib.parse.urlencode({"client_id": sw.CLIENT_ID, "client_secret": sw.CLIENT_SECRET, "grant_type": "authorization_code",
                                   "code": urllib.parse.unquote(code), "redirect_uri": sw.REDIRECT_URI,
                                   "code_verifier": pend[0]}).encode()
    try:
        req = urllib.request.Request("https://oauth2.googleapis.com/token", data=body,
                                     headers={"Content-Type": "application/x-www-form-urlencoded"})
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raise AccountError(f"Google từ chối mã (HTTP {e.code}): {e.read().decode(errors='ignore')[:200]}") from e
    if not data.get("refresh_token"):
        raise AccountError("Google không trả refresh token. Gỡ quyền Antigravity ở myaccount.google.com/permissions rồi thêm lại.")
    email = sw.fetch_user_email(data.get("access_token")) or ""
    if not email:
        raise AccountError("Không đọc được email của tài khoản")
    if state:
        _pending.pop(state, None)
    with _lock:
        accs = [a for a in _load() if a.get("email") != email]
        accs.append({"id": email, "email": email, "refreshToken": data["refresh_token"], "addedAt": int(time.time() * 1000)})
        _save(accs)
    _restart_proxy()
    return email


def remove(email):
    with _lock:
        _save([a for a in _load() if a.get("email") != email])
    _restart_proxy()


def _restart_proxy():
    """The proxy reads its accounts once: stop it, the next call starts one that knows the new list."""
    old, _proxy["server"] = _proxy["server"], None
    if old:
        old.shutdown()
        old.server_close()


def quota(email):
    """Gemini quota left (%), read the same way agyxt does."""
    sw, _ = _mods()
    acc = next((a for a in _load() if a["email"] == email), None)
    if not acc:
        raise AccountError("Không có tài khoản này")
    if acc.get("kind") == "agy_login":
        cur = agy_login()
        if not cur or cur["email"] != email:
            raise AccountError("Antigravity không còn đăng nhập tài khoản này")
        tok = cur["access_token"]
    else:
        tok = sw.refresh_google_token(acc["refreshToken"]).get("access_token")
    q = sw.fetch_account_quota(tok) or {}
    return {k: q.get(k) for k in ("gemini_5h", "gemini_weekly") if k in q}


def agy_env():
    """Environment additions for running agy on a ClipForge account.
    OAuth accounts -> ClipForge proxy. Pinned agy login -> agy's own sign-in, only if it is still that email."""
    accs = _load()
    if any(a.get("kind", "oauth") == "oauth" for a in accs):
        return {"CLOUD_CODE_URL": proxy_url()}
    pinned = [a["email"] for a in accs if a.get("kind") == "agy_login"]
    if not pinned:
        raise AccountError("ClipForge chưa có tài khoản AI (Antigravity). Thêm ở trang Tài khoản.")
    cur = agy_login()
    if not cur or cur["email"] not in pinned:
        raise AccountError(f"Antigravity đang đăng nhập {cur['email'] if cur else 'không ai'}, ClipForge chỉ chạy bằng {', '.join(pinned)}")
    return {}


def proxy_url():
    """Starts (once) and returns the ClipForge agy proxy for OAuth-added accounts."""
    if not any(a.get("kind", "oauth") == "oauth" for a in _load()):
        raise AccountError("ClipForge chưa có tài khoản AI (Antigravity). Thêm ở trang Tài khoản.")
    url = f"http://127.0.0.1:{AGY_PROXY_PORT}"
    with _lock:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", AGY_PROXY_PORT)) == 0:
                return url                      # already serving (this process or the web app)
        _, proxy = _mods()
        oauth_file = SECRETS / "agy_oauth_accounts.json"      # the proxy only sees OAuth entries
        oauth_file.write_text(json.dumps([a for a in _load() if a.get("kind", "oauth") == "oauth"]), encoding="utf-8")
        os.chmod(oauth_file, 0o600)
        server = proxy.AgyProxyServer(host="127.0.0.1", port=AGY_PROXY_PORT, pool=proxy.AccountPool(str(oauth_file)))
        threading.Thread(target=server.serve_forever, daemon=True, name="agy-proxy").start()
        _proxy["server"] = server
    return url
