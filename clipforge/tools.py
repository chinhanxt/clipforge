"""The tools an AI may use on ClipForge. One list, three doors: the chat on the web page, MCP over HTTP (/mcp), MCP over stdio
(`clipforge mcp`). Tools marked ask=True leave the machine or cannot be undone: the chat asks the owner first."""
import base64
import json
import time

from . import db, studio, worker
from .edit import bank
from .studio import Problem

TOOLS = {}


def tool(desc, ask=False, **props):
    """props: name=("type", "what it is", required?)"""
    def wrap(f):
        need = [k for k, v in props.items() if len(v) > 2 and v[2]]
        TOOLS[f.__name__] = {"name": f.__name__, "description": desc, "ask": ask, "run": f,
                             "inputSchema": {"type": "object", "properties": {k: {**({"type": v[0]} if isinstance(v[0], str) else v[0]), "description": v[1]} for k, v in props.items()}, "required": need}}
        return f
    return wrap


NUMS = {"type": "array", "items": {"type": "number"}}
OPS = {"type": "array", "items": {"type": "object"}}


@tool("Videos ClipForge is working on or has finished, newest first, with their progress.")
def list_jobs():
    rows = db.query("SELECT * FROM jobs ORDER BY created DESC LIMIT 20")
    return "\n".join(f"{j['id']} [{j['status']}{' ' + str(j['progress']) + '% ' + (j['step'] or '') if j['status'] == 'running' else ''}] {j['title'][:80]}" + (f" - {j['error'][:120]}" if j["error"] else "") for j in rows) or "none yet"


@tool("Find clips by words in the title or transcript, by job or by score. Best first.", query=("string", "words to look for"), job=("string", "job id"), min_score=("integer", "0-100"), limit=("integer", "default 20"))
def list_clips(query="", job="", min_score=0, limit=20):
    rows = db.query("SELECT c.*, j.title AS jt FROM clips c JOIN jobs j ON j.id=c.job_id WHERE c.score>=? AND (?='' OR c.job_id=?) AND (c.title LIKE ? OR c.transcript LIKE ? OR j.title LIKE ?) ORDER BY c.created DESC, c.score DESC LIMIT ?",
                    (min_score, job, job, *[f"%{query}%"] * 3, min(60, limit)))
    return "\n".join(f"{c['id']} [{c['status']}] {c['score']} pts, {(c.get('secs') or c['end'] - c['start']):.0f}s, style {c.get('style') or '-'}: {c['title']} (from \"{(c['jt'] or '')[:50]}\")" for c in rows) or "no clip matches"


@tool("Start a new job: download a video (YouTube, Twitch, Kick, Vimeo, or a file path on this machine), find the best moments, edit and render them. Returns the job id at once; it takes minutes.",
      url=("string", "link or absolute file path", True), clips=("integer", "how many clips at most, 1-12, default 6"), length=({"type": "string", "enum": ["under30", "30to60", "60to90", "90to180"]}, "clip length in seconds"),
      style=("string", "style id, or auto"), start=("number", "use the source from this second"), end=("number", "to this second"), caption_language=("string", "e.g. vi, en; empty = as spoken"), full_edit=("boolean", "allow every effect, denser edit"))
def make_clips(url, clips=6, length="30to60", style="auto", start=0, end=None, caption_language="", full_edit=False):
    from .app import JobIn, create_job  # noqa: PLC0415
    j = create_job(JobIn(url=url, max_clips=max(1, min(12, int(clips))), length=length, style=style or "auto", start=start or 0, end=end, cap_lang=caption_language or "", full=bool(full_edit)))
    return f"job {j['id']} queued: {j['title']}"


@tool("One clip as text: its words with their numbers, headline, graphics with ids and times, style. Read this before editing.", clip=("string", "clip id", True))
def get_clip(clip):
    return studio.describe(clip)


@tool("See real frames of a clip (rendered exactly like the export) as one picture. Look before and after you change something visual.", clip=("string", "clip id", True), times=(NUMS, "up to 8 clip seconds; empty = the moments with graphics"))
def look_at_clip(clip, times=None):
    return {"image": base64.b64encode(studio.look(clip, times)).decode(), "mime": "image/jpeg"}


@tool("Change a clip. Give all changes of one request together: they become one version the owner can undo.\n" + studio.OPS, clip=("string", "clip id", True), ops=(OPS, "list of operations", True), note=("string", "what you did, max 8 words, in the owner's language", True))
def edit_clip(clip, ops, note=""):
    if isinstance(ops, str):
        ops = json.loads(ops)
    studio.change(clip, ops, note)
    return studio.describe(clip, full=False)


@tool("Let the director make a fresh edit of the whole clip, following a wish in plain words.", clip=("string", "clip id", True), wish=("string", "what the owner wants"), style=("string", "style id"), full_edit=("boolean", "allow every effect"))
def redirect_clip(clip, wish="", style=None, full_edit=False):
    r = studio.redirect(clip, wish, style, full_edit)
    return (r["warning"] + "\n" if r["warning"] else "") + studio.describe(clip, full=False)


@tool("Check a clip for problems: text off the edge, a graphic over the speaker's face, words cut in half, and in the exported file black or frozen picture and loudness.", clip=("string", "clip id", True))
def check_clip(clip):
    return "\n".join(f"[{f['level']}] {f['t']}s {f['msg']}" for f in studio.review(clip)) or "no problem found"


@tool("Export the clip's current version to the final MP4 (about a minute). Do this once the owner is happy or asked for it.", clip=("string", "clip id", True))
def render_clip(clip):
    return studio.render(clip)


@tool("Versions of a clip.", clip=("string", "clip id", True))
def list_versions(clip):
    c, _ = studio.clip_job(clip)
    return "\n".join(f"{v['n']}: {v['note']} ({v['by']})" for v in studio.project.versions(c)) or "none"


@tool("Go back to an earlier version of a clip.", clip=("string", "clip id", True), version=("integer", "version number", True))
def restore_version(clip, version):
    c, _ = studio._ready(clip)
    try:
        old = studio.project._json(studio.project.folder(c) / "versions" / f"{int(version):03d}.json")["edit"]
    except TypeError:
        raise Problem(f"Không có phiên bản {version}") from None
    studio.commit(clip, old, f"Quay lại bản {version}", "Claude")
    return studio.describe(clip, full=False)


@tool("Styles: whole looks (headline, captions, frame, colours, sounds).")
def list_styles():
    return "\n".join(f"{s['id']} ({s['name']}): {s['what']} For {', '.join(s['for'])}." for s in bank.styles().values())


@tool("Templates by kind: graphic (cards), effect (55 moves around a speaker or the picture), hook, caption, transition, with the props they take.",
      kind=({"type": "string", "enum": ["graphic", "effect", "hook", "caption", "transition"]}, "", True), id=("string", "only this template"))
def list_templates(kind, id=""):  # noqa: A002
    from .edit.direct import schema  # noqa: PLC0415
    return "\n".join(f"{b['id']}: {b['what']} | use when {b.get('when', '-')} | {'-'.join(str(x) for x in b.get('secs', []))}s | props: {schema(b)}" + (" | needs a speaker filling the frame" if b.get("person") else "")
                     for b in bank.blocks().values() if b["kind"] == kind and (not id or b["id"] == id)) or "no such template"


@tool("Change the title or the caption text that goes with a post.", clip=("string", "clip id", True), title=("string", ""), caption=("string", "text and hashtags"))
def set_post_text(clip, title=None, caption=None):
    studio.clip_job(clip)
    db.update("clips", clip, **{k: v for k, v in (("title", title), ("caption", caption)) if v})
    studio.tell(type="clip", clip=clip)
    return "saved"


@tool("Posts: what is scheduled, handed over, posted or failed.")
def list_posts():
    from .app import list_posts as rows  # noqa: PLC0415
    t = lambda x: time.strftime("%d/%m %H:%M", time.localtime(x)) if x else "-"  # noqa: E731
    return "\n".join(f"{t(p['scheduled_at'])} [{p['status']}] {p['clip_title']} -> {p['account_handle']}" for p in rows()[:40]) or "nothing scheduled"


@tool("Channels clips can be posted to.")
def list_channels():
    return "\n".join(f"{a['id']}: {a['platform']} {a['handle']} {a['name']} [{a['status']}]" for a in db.query("SELECT * FROM accounts")) or "none connected"


@tool("Schedule finished clips on the owner's channels. This publishes: only when the owner asked for it.", ask=True, clips=({"type": "array", "items": {"type": "string"}}, "clip ids, in order", True),
      channels=({"type": "array", "items": {"type": "string"}}, "channel ids", True), start=("string", "YYYY-MM-DD HH:MM local time", True), every_minutes=("integer", "gap between clips"))
def schedule_posts(clips, channels, start, every_minutes=60):
    from .app import PostIn, schedule  # noqa: PLC0415
    at = time.mktime(time.strptime(start, "%Y-%m-%d %H:%M"))
    r = schedule(PostIn(clip_ids=clips, account_ids=channels, start_at=at, interval_min=every_minutes))
    return f"{len(r['created'])} posts scheduled from {start}"


@tool("Send a finished clip to the owner's Google Drive folder now.", ask=True, clip=("string", "clip id", True))
def send_to_drive(clip):
    c, j = studio.clip_job(clip)
    if c["status"] != "ready":
        raise Problem("Clip chưa xuất xong")
    worker.queue_drive(clip)
    return "queued for Drive"


@tool("The autopilot: which sources it watches, how many clips a day, what it did last.")
def autopilot_status():
    from . import autopilot  # noqa: PLC0415
    return json.dumps(autopilot.status(), ensure_ascii=False)


@tool("Change the autopilot: turn it on or off, sources to watch, clips per day, where finished clips go.", ask=True, changes=("object", 'fields: on, sources [{"url","name"}], per_day, min_score, length, style, deliver ("keep"|"drive"|"post"), channel, times ["20:00"]', True))
def set_autopilot(changes):
    from . import autopilot  # noqa: PLC0415
    return json.dumps(autopilot.save(changes), ensure_ascii=False)


@tool("Learn a new style from an example video: measures its cutting pace, colours and captions and makes a style out of ClipForge's own parts.", video=("string", "link or file path", True), name=("string", "name of the new style"))
def clone_style(video, name=""):
    from .edit import clone  # noqa: PLC0415
    s = clone.make(video, name)
    return f"style {s['id']} ({s['name']}): {s['what']}"


def call(name, args):
    """-> (content list, is_error) in MCP form."""
    from fastapi import HTTPException  # noqa: PLC0415
    t = TOOLS.get(name)
    if not t:
        return [{"type": "text", "text": f"no tool {name}"}], True
    try:
        r = t["run"](**{k: v for k, v in (args or {}).items() if k in t["inputSchema"]["properties"]})
    except HTTPException as e:
        return [{"type": "text", "text": str(e.detail)}], True
    except Problem as e:
        return [{"type": "text", "text": str(e)}], True
    except Exception as e:  # noqa: BLE001
        studio.log.exception("tool %s", name)
        return [{"type": "text", "text": f"{type(e).__name__}: {str(e)[:300]}"}], True
    if isinstance(r, dict) and "image" in r:
        return [{"type": "image", "data": r["image"], "mimeType": r["mime"]}], False
    return [{"type": "text", "text": str(r)}], False


GUIDE = ("ClipForge cuts long videos into vertical clips and edits them from templates. Read a clip with get_clip, change it with edit_clip (all changes of one request in one call), "
         "look_at_clip to see the result, render_clip to export.")


def mcp(msg):
    """One JSON-RPC message of the Model Context Protocol -> reply dict, or None for notifications."""
    mid, method, p = msg.get("id"), msg.get("method"), msg.get("params") or {}
    if mid is None:
        return None
    if method == "initialize":
        r = {"protocolVersion": p.get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}}, "serverInfo": {"name": "clipforge", "version": "2.0"}, "instructions": GUIDE}
    elif method == "tools/list":
        r = {"tools": [{**{k: t[k] for k in ("name", "description", "inputSchema")}, "annotations": {"destructiveHint": t["ask"], "openWorldHint": t["ask"]}} for t in TOOLS.values()]}
    elif method == "tools/call":
        content, bad = call(p.get("name"), p.get("arguments"))
        r = {"content": content, "isError": bad}
    elif method == "ping":
        r = {}
    else:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"unknown method {method}"}}
    return {"jsonrpc": "2.0", "id": mid, "result": r}
