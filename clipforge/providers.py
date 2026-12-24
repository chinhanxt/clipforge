"""Plug-in AI. A provider turns a prompt into text; ClipForge checks the answer, so any model can be swapped in.

Built in: Claude Code, Codex, Gemini CLI, Grok and Antigravity, each with as many accounts as you like (logins.py), plus any OpenAI-compatible
server (Ollama, LM Studio, OpenRouter, OpenAI ...). Each job in ClipForge ("rank", "direct", ...) is wired to one of
them in data/settings.json; when one fails or runs out of quota the next in "fallback" takes over.

Adding one: a function ask(prompt, model, conf, timeout) -> str, registered in PROVIDERS. See docs/PROVIDERS.md.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

from . import logins
from .config import CLAUDE_BIN, CLAUDE_MODEL, LLM, SETTINGS

TASKS = {
    "rank": ("Chọn khoảnh khắc", "Đọc lời thoại, chấm điểm và chọn đoạn hay"),
    "copy": ("Viết tiêu đề", "Tiêu đề, câu mở đầu, caption, hashtag"),
    "direct": ("Đạo diễn", "Chọn phong cách, đồ hoạ, hiệu ứng, nhịp cắt"),
    "translate": ("Dịch phụ đề", "Dịch từng dòng phụ đề"),
    "voiceover": ("Lời lồng tiếng", "Viết lời đọc cho clip không có lời"),
    "chat": ("Trò chuyện", "Trợ lý dựng phim trong phòng dựng"),
}
_lock = threading.Lock()


class ProviderError(RuntimeError):
    pass


# ---------- settings ----------
def settings():
    try:
        return json.loads(SETTINGS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save(**changes):
    with _lock:
        cur = settings()
        for k, v in changes.items():
            cur[k] = {**cur.get(k, {}), **v} if isinstance(v, dict) and k in ("routes", "providers") else v
        tmp = SETTINGS.with_suffix(".tmp")
        tmp.write_text(json.dumps(cur, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(SETTINGS)
    return cur


def conf(pid):
    return settings().get("providers", {}).get(pid, {})


def route(task):
    """-> (provider, model) for a task."""
    s = settings()
    r = s.get("routes", {}).get(task) or s.get("llm") or LLM
    pid, _, model = r.partition(":")
    return (pid if pid in PROVIDERS else "claude"), model or conf(pid).get("model") or ""


def chain(task):
    first = route(task)
    return [first] + [(p, conf(p).get("model") or "") for p in settings().get("fallback", []) if p in PROVIDERS and p != first[0]]


# ---------- running a CLI ----------
def cli(cmd, stdin=None, env=None, cwd=None, timeout=300, name="CLI"):
    try:
        r = subprocess.run(cmd, input=stdin, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env=env, cwd=cwd,
                           **({} if stdin is not None else {"stdin": subprocess.DEVNULL}))
    except FileNotFoundError:
        raise ProviderError(f"{name} chưa cài trên máy") from None
    except subprocess.TimeoutExpired:
        raise ProviderError(f"{name} không trả lời sau {timeout} giây") from None
    if r.returncode:
        raise ProviderError(plain((r.stderr or "") + (r.stdout or ""), name))
    return r.stdout


def plain(text, name=""):
    low = text.lower()
    if any(w in low for w in ("usage limit", "rate limit", "quota", "hit your limit", "429", "out of credits")):
        return f"{name} đã hết hạn mức"
    if "403" in low or "forbidden" in low:
        return f"{name}: máy chủ từ chối (403), không dùng được cho việc tự động"
    if any(w in low for w in ("log in", "login", "unauthorized", "401", "authenticat", "api key")):
        return f"{name} chưa đăng nhập"
    return f"{name}: {' '.join(text.split())[-240:]}"


def active(pid):
    """The account of an AI that ClipForge works with."""
    c = conf(pid)
    aid = c.get("account", "@" + c["profile"] if c.get("profile") else "")
    have = [a["id"] for a in logins.accounts(pid)]
    if aid in have or "" in have:
        return aid if aid in have else ""
    return next((a for a in have if a.startswith("a_")), "")     # a profile found on this machine is only used once it is picked


def use(pid, aid):
    if aid not in [a["id"] for a in logins.accounts(pid)]:
        raise ProviderError("Không có tài khoản này")
    save(providers={pid: {**conf(pid), "account": aid}})


def claude_env(account=None):
    return logins.env("claude", active("claude") if account is None else account)


# ---------- Claude quota ----------
QUOTA_EVERY = 180
_quota = {"at": 0.0, "for": None, "busy": False, "data": {}}


def read_quota(text):
    """What `claude -p /usage` prints -> {"session": {"used", "resets"}, "week": {...}}."""
    out = {}
    for name, key in (("Current session", "session"), ("Current week (all models)", "week")):
        m = re.search(re.escape(name) + r":\s*(\d+)% used(?:.*?resets ([A-Z][a-z]{2}) (\d+)(?:, (\d+)(?::(\d+))?([ap]m))?)?", text)
        if m:
            used, mon, day, h, mi, half = m.groups()
            when = ""
            if mon:
                months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
                when = f"{day}/{months.index(mon) + 1}"
                if h:
                    when = f"{int(h) % 12 + (12 if half == 'pm' else 0):02d}:{mi or '00'} ngày {when}"
            out[key] = {"used": int(used), "resets": when}
    return out


def usage(account=None):
    """The quota of one Claude account, asked from its CLI (costs nothing)."""
    text = cli([CLAUDE_BIN, "-p", "/usage", "--no-session-persistence", "--strict-mcp-config", "--setting-sources", ""], "", claude_env(account), tempfile.gettempdir(), 40, "Claude")
    return read_quota(text) or {"error": "Tài khoản này chưa đăng nhập hoặc không phải gói thuê bao"}


def quota(refresh=False):
    """How much of the Claude plan ClipForge runs on is used. Asked in the background, at most every 3 minutes."""
    acc = active("claude")

    def go():
        try:
            data = usage(acc)
        except ProviderError as e:
            data = {"error": str(e)[:160]}
        _quota.update(at=time.time(), data=data, busy=False)

    with _lock:
        old = _quota["for"] != acc
        if not _quota["busy"] and (old or time.time() - _quota["at"] > (5 if refresh else QUOTA_EVERY)):
            _quota.update(busy=True, data={} if old else _quota["data"], **{"for": acc})
            threading.Thread(target=go, daemon=True).start()
        busy, data = _quota["busy"], _quota["data"]
    return {**data, "account": next((a["name"] for a in logins.accounts("claude") if a["id"] == acc), ""), "loading": busy}


# ---------- providers ----------
SYSTEM = "You do one small writing task for a video editor and answer with a single JSON object, nothing else."


def _claude(prompt, model, c, timeout):
    out = cli([CLAUDE_BIN, "-p", "--model", model or CLAUDE_MODEL, "--output-format", "json", "--tools", "", "--strict-mcp-config", "--setting-sources", "",
               "--disable-slash-commands", "--no-session-persistence", "--system-prompt", SYSTEM], prompt, claude_env(c.get("account")), tempfile.gettempdir(), timeout, "Claude")
    try:
        d = json.loads(out)
    except ValueError:
        return out
    if d.get("is_error"):
        raise ProviderError(plain(str(d.get("result")), "Claude"))
    return d.get("result", "")


def _codex(prompt, model, c, timeout):
    with tempfile.TemporaryDirectory(prefix="cfcodex-") as d:
        last = Path(d) / "answer.txt"
        cli(["codex", "exec", "--skip-git-repo-check", "--sandbox", "read-only", "--ephemeral", "-C", d, "-o", str(last), *(["-m", model] if model else []), "-"],
            SYSTEM + "\n\n" + prompt, logins.env("codex", c["account"]), d, timeout, "Codex")
        return last.read_text(encoding="utf-8") if last.exists() else ""


def _gemini(prompt, model, c, timeout):
    with tempfile.TemporaryDirectory(prefix="cfgem-") as d:
        return cli(["gemini", "--skip-trust", "--approval-mode", "plan", *(["-m", model] if model else []), "-p", SYSTEM], prompt, {**logins.env("gemini", c["account"]), "BROWSER": "/bin/false"}, d, timeout, "Gemini")


def _grok(prompt, model, c, timeout):
    with tempfile.TemporaryDirectory(prefix="cfgrok-") as d:
        return cli(["grok", *(["-m", model] if model else []), "-p", SYSTEM + "\n\n" + prompt], None, {**logins.env("grok", c["account"]), "BROWSER": "/bin/false"}, d, timeout, "Grok")


def _agy(prompt, model, c, timeout):
    from .llm import LLMError, agy_ask  # noqa: PLC0415
    try:
        return agy_ask(prompt, timeout, model)
    except LLMError as e:
        raise ProviderError(str(e)) from e


def _openai(prompt, model, c, timeout):
    m = logins.meta("openai", c["account"])
    if not m:
        raise ProviderError("Chưa thêm máy chủ AI nào")
    base, model, key = m["base_url"], model or m["model"], logins.key_of("openai", c["account"])
    body = {"model": model, "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}], "response_format": {"type": "json_object"}}
    req = urllib.request.Request(base + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json", **({"Authorization": f"Bearer {key}"} if key else {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        raise ProviderError(plain(f"{e.code} {e.read()[:300].decode(errors='replace')}", "Máy chủ AI")) from e
    except (OSError, KeyError, ValueError) as e:
        raise ProviderError(f"Máy chủ AI: {str(e)[:200]}") from e


PROVIDERS = {
    "claude": {"name": "Claude", "ask": _claude, "bin": CLAUDE_BIN, "models": ["sonnet", "opus", "haiku", "fable"], "chat": True},
    "codex": {"name": "Codex", "ask": _codex, "bin": "codex", "models": []},
    "gemini": {"name": "Gemini", "ask": _gemini, "bin": "gemini", "models": []},
    "grok": {"name": "Grok", "ask": _grok, "bin": "grok", "models": []},
    "agy": {"name": "Antigravity", "ask": _agy, "bin": "agy", "models": []},
    "openai": {"name": "Máy chủ riêng", "ask": _openai, "bin": None, "models": []},
}


def ask(pid, model, prompt, timeout=300, account=None):
    c = {**conf(pid), "account": active(pid) if account is None else account}
    return PROVIDERS[pid]["ask"](prompt, model, c, timeout)


def _accounts(pid):
    if pid != "agy":
        now = active(pid)
        return [{**a, "on": a["id"] == now} for a in logins.accounts(pid)]
    from . import ai_accounts  # noqa: PLC0415
    return [{"id": a["email"], "name": a["email"], "note": "Phiên Antigravity trên máy" if a["kind"] == "agy_login" else "Đăng nhập tại ClipForge", "mine": True, "on": True} for a in ai_accounts.accounts()]


def current(pid):
    return next((a for a in _accounts(pid) if a["on"]), None)


def status():
    """For the AI and account pages: what is installed, who is signed in, how it is wired."""
    s, out = settings(), []
    for pid, p in PROVIDERS.items():
        there, acc = not p["bin"] or bool(shutil.which(p["bin"])), _accounts(pid)
        out.append({"id": pid, "name": p["name"], "models": p["models"], "model": conf(pid).get("model", ""), "installed": there, "ready": there and any(a["on"] for a in acc), "chat": bool(p.get("chat")), "accounts": acc,
                    "login": pid in logins.KINDS or pid == "agy", "key": pid in logins.KINDS or pid == "openai", "keys": logins.KINDS.get(pid, {}).get("keys", "")})
    return {"providers": out, "tasks": [{"id": t, "name": n, "what": w, "provider": route(t)[0], "model": route(t)[1]} for t, (n, w) in TASKS.items()], "fallback": s.get("fallback", [])}


def _left(q, one, two):
    return " · ".join(f"còn {q[k]}% {n}" for k, n in (one, two) if k in q)


def check(pid, account=None):
    """Is this account usable? Claude and Antigravity answer with their quota, the others with a one-word question."""
    if pid == "claude" and not logins.key_of(pid, active(pid) if account is None else account):
        q = usage(account)
        if q.get("error"):
            raise ProviderError(q["error"])
        text = _left({k: 100 - v["used"] for k, v in q.items()}, ("session", "phiên"), ("week", "tuần"))
        return {"ok": True, "note": text[:1].upper() + text[1:]}
    if pid == "agy" and account:
        from . import ai_accounts  # noqa: PLC0415
        text = _left({k: round(v or 0) for k, v in ai_accounts.quota(account).items()}, ("gemini_5h", "5 giờ"), ("gemini_weekly", "tuần"))
        return {"ok": bool(text), "note": text[:1].upper() + text[1:], "error": "Không đọc được hạn mức"}
    t = time.time()
    text = ask(pid, conf(pid).get("model") or "", 'Answer exactly {"ok": true}', 90, account)
    return {"ok": "ok" in text, "note": f"Chạy tốt, {time.time() - t:.0f} giây", "error": "Trả lời sai"}
