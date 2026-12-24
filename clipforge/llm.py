"""One door to the language model: render a task prompt, call Claude or agy, repair and validate the JSON.

Every task lives in clipforge/prompts/<task>.md (the "skill" the model reads). A task call:
  1. renders {{vars}} into the prompt,
  2. asks the provider wired to the task (providers.py),
  3. salvages the JSON (fences, smart quotes, trailing commas, raw newlines, prose around it),
  4. runs the task's validator; on errors it asks once more with the exact error list,
  5. raises LLMError if it still fails, so the caller can use its deterministic fallback.
agy runs in a throw-away /tmp/agytxt-* folder and its session is deleted afterwards.
"""
import json
import logging
import os
import re
import subprocess
import sys
import tempfile
import time
import shutil
from pathlib import Path

from . import providers
from .config import AGY_BIN, AGY_MODEL, AGY_TOOLS, PROMPTS


def current_backend(task="rank"):
    """Provider wired to a task on the AI page."""
    return providers.route(task)[0]


log = logging.getLogger("clipforge.llm")


class LLMError(RuntimeError):
    pass


# ---------- prompt files ----------
def render(task, vars):
    text = (PROMPTS / f"{task}.md").read_text(encoding="utf-8")
    def sub(m):
        v = vars.get(m.group(1), "")
        return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    return re.sub(r"\{\{(\w+)\}\}", sub, text)


# ---------- JSON salvage (pattern from autoclip's json_salvage, MIT) ----------
_QUOTES = str.maketrans({"“": '"', "”": '"', "„": '"', "‘": "'", "’": "'"})


def _escape_newlines_in_strings(t):
    out, in_str, esc = [], False, False
    for ch in t:
        if esc:
            out.append(ch); esc = False; continue
        if ch == "\\" and in_str:
            out.append(ch); esc = True; continue
        if ch == '"':
            in_str = not in_str
        elif in_str and ch in "\r\n":
            out.append("\\n"); continue
        out.append(ch)
    return "".join(out)


def salvage(text):
    """Best-effort: the outermost JSON object in a model reply, or None."""
    t = (text or "").strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", t)
    if m:
        t = m.group(1)
    a, b = t.find("{"), t.rfind("}")
    if a < 0 or b <= a:
        return None
    t = t[a:b + 1]
    for cand in (t, t.translate(_QUOTES)):
        cand = _escape_newlines_in_strings(re.sub(r",(\s*[}\]])", r"\1", cand))
        try:
            v = json.loads(cand)
            return v if isinstance(v, dict) else None
        except json.JSONDecodeError:
            continue
    return None


# ---------- agy: works in a folder and leaves a file ----------
AGY_FRAME = """You are a JSON-writing worker. Do exactly ONE thing and nothing else.
Follow the TASK below and save the answer ONLY as one valid JSON file named exactly `out.json` in the current working directory.
Do not create other files, do not write code, do not explain, do not ask questions.
The file must contain only the JSON object (UTF-8, no markdown fences, no comments).

TASK:
{prompt}

When `out.json` is saved, reply with the single word DONE."""


def agy_ask(prompt, timeout, model=""):
    from .ai_accounts import AccountError, agy_env  # noqa: PLC0415
    try:
        extra = agy_env()                        # ClipForge's own agy accounts only
    except AccountError as e:
        raise LLMError(str(e)) from e
    work = Path(tempfile.mkdtemp(prefix="agytxt-", dir="/tmp"))
    try:
        cmd = [AGY_BIN, "--dangerously-skip-permissions", "-p", AGY_FRAME.format(prompt=prompt), "--print-timeout", f"{timeout}s"]
        if model or AGY_MODEL:
            cmd += ["--model", model or AGY_MODEL]
        env = {k: v for k, v in os.environ.items() if k != "CLOUD_CODE_URL"}
        env.update(extra, BROWSER="/bin/false")                                    # never pop a Google sign-in page
        r = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout + 60, stdin=subprocess.DEVNULL, env=env)
        out = work / "out.json"
        if out.exists():
            return out.read_text(encoding="utf-8", errors="replace")
        if r.returncode != 0 and not r.stdout.strip():
            raise LLMError((r.stderr or "Antigravity không chạy")[-400:])
        return r.stdout
    except subprocess.TimeoutExpired as e:
        raise LLMError(f"Antigravity không trả lời sau {timeout} giây") from e
    finally:
        _purge(work)
        shutil.rmtree(work, ignore_errors=True)


def _purge(work):
    try:
        if str(AGY_TOOLS) not in sys.path:
            sys.path.insert(0, str(AGY_TOOLS))
        from agy_cleanup import purge_workspace  # noqa: PLC0415 - optional helper from video-studio
        purge_workspace(work)
    except Exception as e:  # noqa: BLE001 - cleanup must never break a job
        log.warning("agy session cleanup failed: %s", e)


RETRY = """

YOUR PREVIOUS ANSWER WAS REJECTED. Problems:
{errors}
Fix exactly these problems, keep everything else, and answer again with the full JSON."""


def run(task, vars, validate, backend=None, timeout=600, stats=None, partial=False):
    """-> validated result. validate(obj) returns (clean, [errors]); errors -> one retry.
    partial=True: after the retry, return whatever `clean` holds (if not empty) instead of failing.
    backend = "provider" or "provider:model"; default is what the AI page wires to this task, then its fallbacks."""
    key = task.split("_")[0]
    if backend:
        pid, _, model = backend.partition(":")
        order = [(pid, model)]
    else:
        order = providers.chain(key)
    prompt, errors, clean, who = render(task, vars), [], None, ""
    for pid, model in order:
        who, errors, clean = pid, [], None
        for attempt in range(2):
            t0 = time.time()
            try:
                text = providers.ask(pid, model, prompt + (RETRY.format(errors="\n".join(f"- {e}" for e in errors)) if errors else ""), timeout)
            except providers.ProviderError as e:
                errors = [str(e)]
                log.warning("%s/%s: %s", pid, task, e)
                break                                       # this provider is out: next in line
            obj = salvage(text)
            if obj is None:
                errors = ["The answer was not a single valid JSON object."]
            else:
                obj, errors = validate(obj)
                clean = obj
            if stats is not None:
                stats.append({"task": task, "backend": pid, "attempt": attempt + 1, "seconds": round(time.time() - t0, 1),
                              "json_ok": obj is not None, "errors": errors[:8]})
            if not errors:
                return obj
            log.warning("%s/%s attempt %d rejected: %s", pid, task, attempt + 1, "; ".join(errors[:4]))
        if partial and clean:
            return clean
    raise LLMError(f"{who} {task}: " + "; ".join(errors[:4]))
