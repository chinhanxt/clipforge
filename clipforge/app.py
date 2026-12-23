import json
import logging
import shutil
import subprocess
import time
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import autopilot, db, providers, templates, web, worker
from .config import DATA, FONTS, JOBS, LENGTHS, MAX_WINDOW, ROOT, SECRETS, WEB
from .edit import auto, bank, picture
from .pipeline import fetch, run

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
app = FastAPI(title="ClipForge")
db.init()
templates.load()
templates.build_previews()
worker.start()
autopilot.start()
app.include_router(web.r)


@app.middleware("http")
async def own_pages_only(req: Request, go):
    if not web.same_site(req.headers):
        return JSONResponse({"detail": "Chỉ nhận yêu cầu từ chính ClipForge"}, 403)
    res = await go(req)
    if req.url.path.startswith(("/engine", "/blocks", "/styles")) or req.url.path.endswith((".js", ".css", ".html", "/")):
        res.headers["Cache-Control"] = "no-cache"
    return res


MODES = {"auto", "podcast", "gaming", "sports"}


class JobIn(BaseModel):
    url: str
    mode: str = "auto"
    layout: str = "auto"
    start: float = 0
    end: Optional[float] = None
    length: str = "30to60"
    max_clips: int = Field(8, ge=1, le=12)
    lang: str = "auto"
    cap_lang: str = ""
    captions: bool = True
    hook: bool = True
    voiceover: bool = True
    caption_style: str = "auto"
    hook_style: str = "auto"
    style: str = "auto"
    full: bool = False                      # every effect allowed, not only the style's own graphics
    tighten: bool | str = "auto"
    sfx: bool = True
    drive: Optional[bool] = None            # send good clips to Drive when done; None = the general setting
    handle: str = ""


class ClipPatch(BaseModel):
    title: Optional[str] = None
    hook: Optional[str] = None
    caption: Optional[str] = None
    start: Optional[float] = None
    end: Optional[float] = None
    layout: Optional[str] = None
    caption_style: Optional[str] = None
    hook_style: Optional[str] = None
    voiceover: Optional[str] = None


class PostIn(BaseModel):
    clip_ids: list[str]
    account_ids: list[str]
    start_at: Optional[float] = None       # unix seconds; None = now
    interval_min: int = 0
    captions: dict[str, str] = {}           # clip_id -> caption override
    credit: str = ""                         # appended to every caption, e.g. "Nguồn: IShowSpeed"


class AccountIn(BaseModel):
    platform: str


def _public_clip(c):
    if not c:
        return c
    v = int(Path(c["file"]).stat().st_mtime) if c.get("file") and Path(c["file"]).exists() else 0
    c["video_url"] = f"/media/{c['job_id']}/clips/{c['idx']:02d}.mp4?v={v}" if c.get("status") == "ready" else None
    c["thumb_url"] = f"/media/{c['job_id']}/clips/{c['idx']:02d}.jpg?v={v}" if c.get("status") in ("ready", "archived") else None
    return c


# ---------- jobs ----------

@app.get("/api/probe")
def probe(url: str):
    try:
        info = fetch.probe(url)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, f"Không đọc được link: {e}")
    info.pop("_raw_heatmap", None)
    return info


@app.post("/api/jobs")
def create_job(j: JobIn):
    if j.mode not in MODES or j.length not in LENGTHS:
        raise HTTPException(400, "Tham số không hợp lệ")
    for kind, v in (("layout", j.layout), ("caption", j.caption_style), ("hook", j.hook_style)):
        if v != "auto" and not (kind == "layout" and v in picture.LAYOUTS or kind == "caption" and v in auto.OLD_CAPTION) and not templates.valid(kind, v, j.mode):
            raise HTTPException(400, f"Mẫu {kind} '{v}' không dùng được cho loại video này")
    if j.style != "auto" and j.style not in bank.styles():
        raise HTTPException(400, f"Không có phong cách '{j.style}'")
    try:
        info = fetch.probe(j.url)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, f"Không đọc được link: {e}")
    if info["is_live"]:
        raise HTTPException(400, "Video đang live. Chờ stream kết thúc rồi dán link VOD.")
    dur = info["duration"] or 0
    end = j.end if j.end is not None else dur
    if dur:
        end = min(end, dur)
    if end - j.start > MAX_WINDOW:
        end = j.start + MAX_WINDOW
    if end - j.start < 20:
        raise HTTPException(400, "Đoạn xử lý quá ngắn (tối thiểu 20 giây).")
    jid = db.new_id("job")
    d = JOBS / jid
    d.mkdir(parents=True, exist_ok=True)
    (d / "info.json").write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
    db.insert("jobs", id=jid, url=info["url"], title=info["title"], channel=info["channel"], duration=dur,
              thumb=info["thumb"], mode=j.mode, layout=j.layout, start=j.start, end=end, length=j.length,
              max_clips=j.max_clips, lang=j.lang, cap_lang=j.cap_lang,
              options={"captions": j.captions, "hook": j.hook, "voiceover": j.voiceover,
                       "caption": j.caption_style, "hook_style": j.hook_style, "style": None if j.style == "auto" else j.style, "full": j.full,
                       "tighten": j.tighten, "sfx": j.sfx, "handle": j.handle.strip()[:30], "drive": providers.settings().get("auto_drive", True) if j.drive is None else j.drive}, status="queued", step="queued", progress=0)
    worker.wake()
    return db.get("jobs", jid)


@app.get("/api/jobs")
def list_jobs():
    jobs = db.query("SELECT * FROM jobs ORDER BY created DESC LIMIT 200")
    counts = {r["job_id"]: r["n"] for r in db.query("SELECT job_id, COUNT(*) n FROM clips WHERE status='ready' GROUP BY job_id")}
    for j in jobs:
        j["clips"] = counts.get(j["id"], 0)
    return jobs


@app.get("/api/jobs/{jid}")
def get_job(jid: str):
    j = db.get("jobs", jid)
    if not j:
        raise HTTPException(404)
    j["clips"] = [_public_clip(c) for c in db.query("SELECT * FROM clips WHERE job_id=? ORDER BY score DESC, idx", (jid,))]
    return j


@app.post("/api/jobs/{jid}/cancel")
def cancel_job(jid: str):
    j = db.get("jobs", jid)
    if not j:
        raise HTTPException(404)
    if j["status"] in ("queued", "running"):
        db.update("jobs", jid, status="cancelled", finished=time.time())
    return db.get("jobs", jid)


@app.post("/api/jobs/{jid}/retry")
def retry_job(jid: str):
    j = db.get("jobs", jid)
    if not j:
        raise HTTPException(404)
    db.update("jobs", jid, status="queued", step="queued", progress=0, error=None, finished=None)
    worker.wake()
    return db.get("jobs", jid)


@app.delete("/api/jobs/{jid}")
def delete_job(jid: str):
    j = db.get("jobs", jid)
    if not j:
        raise HTTPException(404)
    if j["status"] == "running":
        raise HTTPException(409, "Job đang chạy, huỷ trước rồi xoá.")
    db.execute("DELETE FROM posts WHERE clip_id IN (SELECT id FROM clips WHERE job_id=?) AND status='scheduled'", (jid,))
    db.execute("DELETE FROM clips WHERE job_id=?", (jid,))
    db.delete("jobs", jid)
    shutil.rmtree(JOBS / jid, ignore_errors=True)
    return {"ok": True}


# ---------- clips ----------

@app.get("/api/clips")
def list_clips():
    rows = db.query("SELECT c.*, j.title AS job_title, j.mode AS mode, j.channel AS channel, j.start AS job_start, j.url AS job_url, j.thumb AS job_thumb FROM clips c JOIN jobs j ON j.id=c.job_id "
                    "WHERE c.status IN ('ready','rendering','queued','archived') ORDER BY c.created DESC LIMIT 300")
    return [_public_clip(c) for c in rows]


@app.get("/api/clips/{cid}")
def get_clip(cid: str):
    c = db.get("clips", cid)
    if not c:
        raise HTTPException(404, "Không có clip này")
    return _public_clip(c)


@app.patch("/api/clips/{cid}")
def patch_clip(cid: str, p: ClipPatch):
    c = db.get("clips", cid)
    if not c:
        raise HTTPException(404)
    changes = {k: v for k, v in p.model_dump().items() if v is not None}
    if c.get("rev"):                                           # made by the studio engine: pictures change there, texts here
        db.update("clips", cid, **{k: v for k, v in changes.items() if k in ("title", "caption")})
        return _public_clip(db.get("clips", cid))
    s, e = changes.get("start", c["start"]), changes.get("end", c["end"])
    if e - s < 3:
        raise HTTPException(400, "Clip phải dài ít nhất 3 giây.")
    job = db.get("jobs", c["job_id"])
    for kind, col in (("layout", "layout"), ("caption", "caption_style"), ("hook", "hook_style")):
        if col in changes and not templates.valid(kind, changes[col], job["mode"]):
            raise HTTPException(400, f"Mẫu '{changes[col]}' không dùng được cho loại video này")
    if not any(changes.get(k) != c.get(k) for k in changes):
        return _public_clip(c)
    db.update("clips", cid, **changes)
    if {"hook", "start", "end", "layout", "caption_style", "hook_style", "voiceover"} & {k for k in changes if changes[k] != c.get(k)}:
        worker.queue_rerender(cid)
    return _public_clip(db.get("clips", cid))


@app.post("/api/clips/{cid}/rerender")
def rerender_clip(cid: str):
    if not db.get("clips", cid):
        raise HTTPException(404)
    worker.queue_rerender(cid)
    return {"ok": True}


@app.get("/api/clips/{cid}/download")
def download_clip(cid: str):
    c = db.get("clips", cid)
    if not c or not c.get("file") or not Path(c["file"]).exists():
        raise HTTPException(404)
    name = "".join(ch for ch in (c["title"] or "clip") if ch.isalnum() or ch in " -_")[:60].strip() or "clip"
    return FileResponse(c["file"], media_type="video/mp4", filename=f"{name}.mp4")


# ---------- templates ----------

@app.get("/api/templates")
def list_templates():
    return templates.public()


@app.post("/api/templates/reload")
def reload_templates():
    templates.load()
    templates.build_previews(force=True)
    return templates.public()


# ---------- accounts ----------

@app.get("/api/accounts")
def list_accounts():
    accs = db.query("SELECT * FROM accounts ORDER BY created")
    for a in accs:
        data = a.pop("data", None) or {}
        a["error"], a["via"], a["topic"] = data.get("error"), data.get("via"), data.get("topic")
    return accs


@app.get("/api/muse")
def muse_status():
    from .publish import muse
    return {"cookies": muse.has_cookies(), "thread_url": muse.THREAD_URL, "sync": worker.state.get("muse_sync")}


class MuseCookiesIn(BaseModel):
    raw: str


@app.post("/api/muse/cookies")
def muse_cookies(m: MuseCookiesIn):
    from .publish import muse
    try:
        muse.save_cookies(m.raw)
    except (ValueError, muse.MuseError) as e:
        raise HTTPException(400, str(e)) from e
    return {"ok": True}


class MuseSyncIn(BaseModel):
    ask: bool = True


@app.post("/api/muse/sync")
def muse_sync(m: MuseSyncIn):
    worker.sync_muse_channels(m.ask)
    return {"ok": True}


@app.get("/api/accounts/setup")
def account_setup():
    from .publish.youtube import CLIENT_SECRET
    return {"youtube_client_secret": CLIENT_SECRET.exists(), "youtube_client_secret_path": str(CLIENT_SECRET),
            "chrome": bool(shutil.which("google-chrome"))}


@app.post("/api/accounts")
def add_account(a: AccountIn):
    if a.platform == "youtube":
        raise HTTPException(400, "Kênh YouTube lấy từ Muse: bấm Đồng bộ kênh từ Muse")
    if a.platform != "tiktok":
        raise HTTPException(400)
    aid = db.new_id("acc")
    db.insert("accounts", id=aid, platform=a.platform, name="", handle="", status="connecting", data={})
    worker.connect_account(aid, a.platform)
    return db.get("accounts", aid)


@app.delete("/api/accounts/{aid}")
def delete_account(aid: str):
    db.execute("DELETE FROM posts WHERE account_id=? AND status='scheduled'", (aid,))
    db.delete("accounts", aid)
    shutil.rmtree(SECRETS / "tiktok" / aid, ignore_errors=True)
    return {"ok": True}


# ---------- AI accounts (which model writes, and ClipForge's own agy logins) ----------

@app.get("/api/ai")
def ai_status():
    from . import ai_accounts
    from .llm import current_backend
    return {"llm": current_backend(), "accounts": ai_accounts.accounts()}


class AISettingsIn(BaseModel):
    llm: str


@app.post("/api/ai/settings")
def ai_settings(a: AISettingsIn):
    from .config import SETTINGS
    if a.llm not in ("claude", "agy"):
        raise HTTPException(400)
    from . import ai_accounts
    if a.llm == "agy" and not ai_accounts.accounts():
        raise HTTPException(400, "Thêm tài khoản agy cho ClipForge trước khi chuyển sang agy")
    cur = json.loads(SETTINGS.read_text(encoding="utf-8")) if SETTINGS.exists() else {}
    cur["llm"] = a.llm
    SETTINGS.write_text(json.dumps(cur), encoding="utf-8")
    return {"llm": a.llm}


@app.post("/api/ai/login")
def ai_login():
    from . import ai_accounts
    return ai_accounts.start_login()


class AILoginIn(BaseModel):
    pasted: str
    state: str | None = None


@app.post("/api/ai/login/finish")
def ai_login_finish(a: AILoginIn):
    from . import ai_accounts
    try:
        return {"email": ai_accounts.finish_login(a.pasted, a.state)}
    except ai_accounts.AccountError as e:
        raise HTTPException(400, str(e)) from e


@app.delete("/api/ai/accounts/{email}")
def ai_remove(email: str):
    from . import ai_accounts
    ai_accounts.remove(email)
    return {"ok": True}


@app.get("/api/ai/accounts/{email}/quota")
def ai_quota(email: str):
    from . import ai_accounts
    try:
        return ai_accounts.quota(email)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, str(e)[:200]) from e


# ---------- posts ----------

@app.post("/api/posts")
def schedule(p: PostIn):
    start = p.start_at or time.time()
    created = []
    for i, cid in enumerate(p.clip_ids):
        c = db.get("clips", cid)
        if not c or c["status"] != "ready":
            raise HTTPException(400, f"Clip {cid} chưa sẵn sàng")
        cap = (p.captions.get(cid) or c["caption"] or c["title"] or "").strip()
        if p.credit:
            cap = f"{cap}\n{p.credit}".strip()
        when = start + i * p.interval_min * 60
        for aid in p.account_ids:
            acc = db.get("accounts", aid)
            if not acc or acc["status"] != "ok":
                raise HTTPException(400, "Tài khoản chưa kết nối")
            pid = db.new_id("post")
            db.insert("posts", id=pid, clip_id=cid, account_id=aid, platform=acc["platform"], caption=cap,
                      scheduled_at=when, status="scheduled")
            created.append(pid)
    worker.wake_poster()
    return {"created": created}


@app.get("/api/posts")
def list_posts():
    return db.query("SELECT p.*, c.title AS clip_title, c.job_id, c.idx, a.name AS account_name, a.handle AS account_handle "
                    "FROM posts p LEFT JOIN clips c ON c.id=p.clip_id LEFT JOIN accounts a ON a.id=p.account_id "
                    "ORDER BY p.scheduled_at DESC LIMIT 500")


@app.delete("/api/posts/{pid}")
def delete_post(pid: str):
    p = db.get("posts", pid)
    if p and p["status"] in ("scheduled", "failed"):
        db.delete("posts", pid)
    return {"ok": True}


@app.post("/api/posts/{pid}/retry")
def retry_post(pid: str):
    p = db.get("posts", pid)
    db.update("posts", pid, status="scheduled", scheduled_at=max(time.time(), p["scheduled_at"] or 0) if p else time.time(), error=None)
    worker.wake_poster()
    return db.get("posts", pid)


# ---------- system ----------

@app.get("/api/system")
def system():
    gpu = ""
    try:
        gpu = subprocess.run(["nvidia-smi", "--query-gpu=name,utilization.gpu,memory.used,memory.total",
                              "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        pass
    week = time.time() - 7 * 86400
    return {
        "gpu": gpu,
        "current": worker.state["current"],
        "queued": len(db.query("SELECT id FROM jobs WHERE status='queued'")),
        "auto_drive": providers.settings().get("auto_drive", True),
        "posted_week": len(db.query("SELECT id FROM posts WHERE status='posted' AND posted_at>=?", (week,))),
    }


for part in ("engine", "blocks", "styles"):
    app.mount(f"/{part}", files := StaticFiles(directory=str(ROOT / part)), name=part)
    files.all_directories.insert(0, DATA / part)                 # the owner's own templates
app.mount("/media", StaticFiles(directory=str(JOBS)), name="media")
app.mount("/tfonts", StaticFiles(directory=str(FONTS)), name="tfonts")
app.mount("/previews", StaticFiles(directory=str(templates.PREVIEWS)), name="previews")
app.mount("/", StaticFiles(directory=str(WEB), html=True), name="web")
