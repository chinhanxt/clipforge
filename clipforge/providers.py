"""Plug-in AI. A provider turns a prompt into text; ClipForge checks the answer, so any model can be swapped in.

Built in: Claude Code, Codex, Gemini CLI, Grok and agy as they are signed in on this machine, plus any OpenAI-compatible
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

from .config import CLAUDE_BIN, CLAUDE_MODEL, LLM, SECRETS, SETTINGS

KEYS = SECRETS / "providers.json"
PROFILES = Path(os.environ.get("CLIPFORGE_CLAUDE_PROFILES", Path.home() / ".claude_profiles"))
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


def _keys():
    try:
        return json.loads(KEYS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_key(pid, key):
    k = {**_keys(), pid: key}
    KEYS.touch(mode=0o600)
    KEYS.write_text(json.dumps({a: b for a, b in k.items() if b}), encoding="utf-8")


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


def claude_env(profile=None):
    """Environment for a Claude run that does not inherit the caller's session; profile = folder in ~/.claude_profiles."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC"))}
    prof = conf("claude").get("profile") if profile is None else profile
    if prof and (PROFILES / prof).is_dir():
        env["CLAUDE_CONFIG_DIR"] = str(PROFILES / prof)
    elif os.environ.get("CLAUDE_CONFIG_DIR"):
        env["CLAUDE_CONFIG_DIR"] = os.environ["CLAUDE_CONFIG_DIR"]
    return env


def claude_profiles():
    return sorted(p.name for p in PROFILES.iterdir() if (p / ".credentials.json").exists()) if PROFILES.is_dir() else []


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


def quota(refresh=False):
    """How much of the Claude plan ClipForge runs on is used. Asks the CLI (costs no quota) in the background, at most every 3 minutes."""
    prof = conf("claude").get("profile") or ""

    def go():
        try:
            text = cli([CLAUDE_BIN, "-p", "/usage", "--no-session-persistence", "--strict-mcp-config", "--setting-sources", ""], "", claude_env(), tempfile.gettempdir(), 40, "Claude")
            data = read_quota(text) or {"error": "Claude trên máy chưa đăng nhập gói thuê bao"}
        except ProviderError as e:
            data = {"error": str(e)[:160]}
        _quota.update(at=time.time(), data=data, busy=False)

    with _lock:
        old = _quota["for"] != prof
        if not _quota["busy"] and (old or time.time() - _quota["at"] > (5 if refresh else QUOTA_EVERY)):
            _quota.update(busy=True, data={} if old else _quota["data"], **{"for": prof})
            threading.Thread(target=go, daemon=True).start()
        return {**_quota["data"], "profile": prof, "loading": _quota["busy"]}


# ---------- providers ----------
SYSTEM = "You do one small writing task for a video editor and answer with a single JSON object, nothing else."


def _claude(prompt, model, c, timeout):
    out = cli([CLAUDE_BIN, "-p", "--model", model or CLAUDE_MODEL, "--output-format", "json", "--tools", "", "--strict-mcp-config", "--setting-sources", "",
               "--disable-slash-commands", "--no-session-persistence", "--system-prompt", SYSTEM], prompt, claude_env(), tempfile.gettempdir(), timeout, "Claude")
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
            SYSTEM + "\n\n" + prompt, None, d, timeout, "Codex")
        return last.read_text(encoding="utf-8") if last.exists() else ""


def _gemini(prompt, model, c, timeout):
    with tempfile.TemporaryDirectory(prefix="cfgem-") as d:
        return cli(["gemini", "--skip-trust", "--approval-mode", "plan", *(["-m", model] if model else []), "-p", SYSTEM], prompt, {**os.environ, "BROWSER": "/bin/false"}, d, timeout, "Gemini")


def _grok(prompt, model, c, timeout):
    with tempfile.TemporaryDirectory(prefix="cfgrok-") as d:
        return cli(["grok", *(["-m", model] if model else []), "-p", SYSTEM + "\n\n" + prompt], None, {**os.environ, "BROWSER": "/bin/false"}, d, timeout, "Grok")


def _agy(prompt, model, c, timeout):
    from .llm import LLMError, agy_ask  # noqa: PLC0415
    try:
        return agy_ask(prompt, timeout, model)
    except LLMError as e:
        raise ProviderError(str(e)) from e


def _openai(prompt, model, c, timeout):
    base = (c.get("base_url") or "http://127.0.0.1:11434/v1").rstrip("/")
    if not model:
        raise ProviderError("Chưa chọn model cho máy chủ OpenAI-compatible")
    body = {"model": model, "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}], "response_format": {"type": "json_object"}}
    req = urllib.request.Request(base + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json", **({"Authorization": f"Bearer {_keys()['openai']}"} if _keys().get("openai") else {})})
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
    "agy": {"name": "agy", "ask": _agy, "bin": "agy", "models": []},
    "openai": {"name": "Máy chủ riêng", "ask": _openai, "bin": None, "models": []},
}


def ask(pid, model, prompt, timeout=300):
    return PROVIDERS[pid]["ask"](prompt, model, conf(pid), timeout)


def status():
    """For the AI page: what is installed, how it is wired."""
    s = settings()
    out = []
    for pid, p in PROVIDERS.items():
        c = conf(pid)
        out.append({"id": pid, "name": p["name"], "models": p["models"], "model": c.get("model", ""), "ready": bool(p["bin"] and shutil.which(p["bin"])) or pid == "openai" and bool(c.get("model")),
                    "chat": bool(p.get("chat")), **({"base_url": c.get("base_url", "http://127.0.0.1:11434/v1"), "has_key": bool(_keys().get("openai"))} if pid == "openai" else {}),
                    **({"profiles": claude_profiles(), "profile": c.get("profile", "")} if pid == "claude" else {})})
    return {"providers": out, "tasks": [{"id": t, "name": n, "what": w, "provider": route(t)[0], "model": route(t)[1]} for t, (n, w) in TASKS.items()], "fallback": s.get("fallback", [])}


def test(pid):
    import time
    t = time.time()
    text = ask(pid, conf(pid).get("model") or "", 'Answer exactly {"ok": true}', 90)
    return {"ok": "ok" in text, "seconds": round(time.time() - t, 1)}
