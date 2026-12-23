"""Talk to the Claude Code signed in on this machine from the web page. One `claude` process per conversation, kept open,
spoken to in stream-json both ways (the way claude-live-ui does it). It has no shell and no files: only ClipForge's tools."""
import json
import logging
import os
import subprocess
import tempfile
import threading
import time
import uuid

from . import db, providers, studio
from .config import CLAUDE_BIN, CLAUDE_MODEL, DATA, PORT
from .tools import TOOLS

log = logging.getLogger("clipforge.chat")
CHATS = DATA / "chats"
CHATS.mkdir(exist_ok=True)
IDLE = 20 * 60
SYSTEM = """You are the video editor inside ClipForge, a studio on the owner's own computer that turns long videos into short vertical clips.
You work only through the clipforge tools; you have no shell and no files. The owner sees the clip next to this chat and it updates as you edit.

How you work:
- Do what is asked, then say what changed in one or two short sentences. Answer in the owner's language (usually Vietnamese), plainly, without emoji.
- Read the clip (get_clip) before changing it. Put all changes of one request in one edit_clip call.
- After a visual change, look_at_clip at the moments you touched. If something is cut off, covers a face or is hard to read, fix it before you answer.
- Templates do the drawing. Pick what shows the thing being said; fewer is better. Never invent numbers, names or quotes. At most one slow camera push per clip, never repeated zooms.
- "Notes" from the owner come with a time and sometimes a graphic id: handle each one and say briefly how.
- Do not export or post unless asked. If a request is unclear but one reading is likely, do that and say so."""


class Session:
    def __init__(self, chat):
        self.id, self.chat = chat["id"], chat
        self.proc, self.busy, self.asks, self.last, self.lock = None, False, {}, time.time(), threading.RLock()
        self.subs = set()

    # ----- events to the page, kept in data/chats/<id>.jsonl
    def emit(self, ev, keep=True):
        ev = {**ev, "chat": self.id}
        if keep:
            with open(CHATS / f"{self.id}.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps({**ev, "at": time.time()}, ensure_ascii=False) + "\n")
        studio.tell(**ev)

    def start(self):
        c = db.get("chats", self.id)
        model = c.get("model") or providers.route("chat")[1] or CLAUDE_MODEL
        conf = {"mcpServers": {"clipforge": {"type": "http", "url": f"http://127.0.0.1:{PORT}/mcp"}}}
        cmd = [CLAUDE_BIN, "--print", "--verbose", "--input-format=stream-json", "--output-format=stream-json", "--include-partial-messages", "--permission-prompt-tool", "stdio",
               "--permission-mode", "default", "--model", model, "--tools", "", "--strict-mcp-config", "--mcp-config", json.dumps(conf), "--setting-sources", "", "--disable-slash-commands",
               "--allowedTools", ",".join(f"mcp__clipforge__{n}" for n, t in TOOLS.items() if not t["ask"]), "--system-prompt", SYSTEM]
        if c.get("session"):
            cmd += ["--resume", c["session"]]
        env = providers.claude_env()
        env["MCP_TOOL_TIMEOUT"] = "900000"
        work = CHATS / "work"                                  # one stable folder, so --resume finds the session again
        work.mkdir(exist_ok=True)
        self.err = tempfile.TemporaryFile("w+")
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.err, text=True, encoding="utf-8", errors="replace", bufsize=1, env=env, cwd=work, start_new_session=True)
        threading.Thread(target=self._read, args=(self.proc,), daemon=True).start()

    def _write(self, o):
        self.proc.stdin.write(json.dumps(o, ensure_ascii=False) + "\n")
        self.proc.stdin.flush()

    def send(self, text, context=""):
        with self.lock:
            self.last = time.time()
            self.emit({"type": "user", "text": text})
            if not self.chat.get("title"):
                self.chat["title"] = text[:60]
                db.update("chats", self.id, title=text[:60])
            db.update("chats", self.id, updated=time.time())
            if not self.proc or self.proc.poll() is not None:
                self.start()
            self.busy = True
            self.emit({"type": "busy", "on": True}, keep=False)
            body = f"<context>{context}</context>\n{text}" if context else text
            try:
                self._write({"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": body}]}})
            except (BrokenPipeError, OSError):
                self._gone()

    def stop(self):
        if self.proc and self.proc.poll() is None and self.busy:
            self._write({"type": "control_request", "request_id": uuid.uuid4().hex, "request": {"subtype": "interrupt"}})

    def answer(self, ask, ok):
        a = self.asks.pop(ask, None)
        if a:
            r = {"behavior": "allow", "updatedInput": a["input"]} if ok else {"behavior": "deny", "message": "The owner said no."}
            self._write({"type": "control_response", "response": {"subtype": "success", "request_id": ask, "response": r}})
            self.emit({"type": "answered", "ask": ask, "ok": ok})

    def close(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
        self.proc, self.busy = None, False

    def _gone(self):
        self.err.seek(0)
        text = self.err.read()[-1500:]
        if self.busy:
            session = db.get("chats", self.id).get("session")
            if session and "No conversation found" in text:
                db.update("chats", self.id, session=None)       # signed in as someone else now: start fresh next time
                text = "Phiên cũ không còn, gửi lại để bắt đầu phiên mới"
            self.emit({"type": "error", "text": providers.plain(text, "Claude") if text else "Claude dừng đột ngột"})
        self.busy = False
        self.emit({"type": "busy", "on": False}, keep=False)

    def _read(self, proc):
        said = False
        for line in proc.stdout:
            try:
                m = json.loads(line)
            except ValueError:
                continue
            kind = m.get("type")
            if kind == "system" and m.get("subtype") == "init":
                db.update("chats", self.id, session=m.get("session_id"))
                bad = [s for s in m.get("mcp_servers", []) if s.get("status") not in ("connected", "pending")]
                if bad:
                    self.emit({"type": "error", "text": "Claude chưa nối được bộ công cụ ClipForge"}, keep=False)
            elif kind == "stream_event":
                e = m["event"]
                d = e.get("delta", {})
                if d.get("type") == "text_delta":
                    self.emit({"type": "delta", "text": d["text"]}, keep=False)
                elif d.get("type") == "thinking_delta":
                    self.emit({"type": "thinking"}, keep=False)
            elif kind == "assistant":
                for b in m["message"].get("content", []):
                    if b["type"] == "text" and b["text"].strip():
                        said = True
                        self.emit({"type": "say", "text": b["text"]})
                    elif b["type"] == "tool_use":
                        self.emit({"type": "tool", "id": b["id"], "name": b["name"].split("__")[-1], "input": b["input"]})
            elif kind == "user":
                for b in m["message"].get("content", []) if isinstance(m["message"].get("content"), list) else []:
                    if b.get("type") == "tool_result":
                        c = b.get("content")
                        text = c if isinstance(c, str) else "\n".join(x.get("text", "[hình]") for x in c or [])
                        self.emit({"type": "tool_done", "id": b["tool_use_id"], "ok": not b.get("is_error"), "text": text[:600]})
            elif kind == "control_request" and m["request"].get("subtype") == "can_use_tool":
                r = m["request"]
                self.asks[m["request_id"]] = {"input": r.get("input", {})}
                self.emit({"type": "ask", "ask": m["request_id"], "name": r["tool_name"].split("__")[-1], "input": r.get("input", {})})
            elif kind == "result":
                self.busy, self.last = False, time.time()
                if m.get("is_error") and not said:
                    self.emit({"type": "error", "text": providers.plain(str(m.get("result") or m.get("subtype")), "Claude")})
                said = False
                self.emit({"type": "busy", "on": False}, keep=False)
        if proc is self.proc:
            proc.wait()
            self._gone()


_sessions, _guard = {}, threading.Lock()


def session(chat_id):
    with _guard:
        if chat_id not in _sessions:
            c = db.get("chats", chat_id)
            if not c:
                raise KeyError(chat_id)
            _sessions[chat_id] = Session(c)
        return _sessions[chat_id]


def create(clip="", model=""):
    return db.get("chats", db.insert("chats", id=db.new_id("chat"), title="", clip_id=clip, model=model, updated=time.time()))


def history(chat_id):
    try:
        rows = [json.loads(x) for x in (CHATS / f"{chat_id}.jsonl").read_text(encoding="utf-8").splitlines()]
    except OSError:
        rows = []
    s = _sessions.get(chat_id)
    done = {r["ask"] for r in rows if r["type"] == "answered"}
    return [{**r, "dead": True} if r["type"] == "ask" and r["ask"] not in done and not (s and r["ask"] in s.asks) else r for r in rows], bool(s and s.busy)


def remove(chat_id):
    s = _sessions.pop(chat_id, None)
    if s:
        s.close()
    db.delete("chats", chat_id)
    (CHATS / f"{chat_id}.jsonl").unlink(missing_ok=True)


def _reaper():
    while True:
        time.sleep(60)
        for s in list(_sessions.values()):
            if s.proc and not s.busy and time.time() - s.last > IDLE:
                s.close()


threading.Thread(target=_reaper, daemon=True, name="chat-reaper").start()
