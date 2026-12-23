"""Background threads: one heavy-work lane (jobs + re-renders, strictly one at a time) and the post scheduler."""
import json
import logging
import queue
import threading
import time
import traceback

from . import db
from .config import MUSE_CHANNELS
from .pipeline import run
from .publish import drive, muse, tiktok, youtube

log = logging.getLogger("clipforge.worker")
_rerenders: "queue.Queue[str]" = queue.Queue()
_wake = threading.Event()
_post_wake = threading.Event()
state = {"current": None, "muse_sync": None}


def wake():
    _wake.set()


def queue_rerender(clip_id):
    db.update("clips", clip_id, status="queued")
    _rerenders.put(clip_id)
    _wake.set()


def _heavy_loop():
    while True:
        try:
            clip_id = _rerenders.get_nowait()
        except queue.Empty:
            clip_id = None
        if clip_id:
            state["current"] = {"kind": "rerender", "id": clip_id}
            run.rerender(clip_id)
            state["current"] = None
            continue
        jobs = db.query("SELECT id FROM jobs WHERE status='queued' ORDER BY created LIMIT 1")
        if not jobs:
            _wake.wait(5)
            _wake.clear()
            continue
        jid = jobs[0]["id"]
        db.update("jobs", jid, status="running", step="queued", progress=0, error=None)
        state["current"] = {"kind": "job", "id": jid}
        try:
            warn = run.process(jid)
            db.update("jobs", jid, status="done", step="done", progress=100, finished=time.time(), error=warn or None)
        except run.Cancelled:
            db.execute("DELETE FROM clips WHERE job_id=? AND status IN ('queued','rendering')", (jid,))
        except Exception as e:  # noqa: BLE001
            log.error("job %s failed\n%s", jid, traceback.format_exc())
            db.update("jobs", jid, status="failed", error=str(e)[:500], finished=time.time())
        state["current"] = None


def post_one(post):
    clip = db.get("clips", post["clip_id"])
    acc = db.get("accounts", post["account_id"])
    if not clip or not acc or not clip.get("file"):
        raise RuntimeError("Clip hoặc tài khoản không còn tồn tại.")
    job = db.get("jobs", clip["job_id"])
    if acc["platform"] == "youtube":
        url, token = youtube.upload(acc, clip["file"], clip["title"], post["caption"], job["mode"] if job else "podcast")
        data = acc["data"]
        data["token"] = token
        db.update("accounts", acc["id"], data=data)
        return url
    if acc["platform"] == "tiktok":
        return tiktok.upload(acc, clip["file"], post["caption"])
    raise RuntimeError(f"Nền tảng không hỗ trợ: {acc['platform']}")


MUSE_WAIT = 30 * 3600      # no answer from Muse after this -> failed (Muse may hold uploads until YouTube's window frees)
MUSE_BATCH = 6             # clips per hand-off message (each carries its video file)
MUSE_DAILY = 10            # YouTube caps uploads per channel at about 10 per rolling 24 h (unverified channels)
LIMIT_WORDS = ("giới hạn", "limit", "24 giờ", "24 hours")


def _muse_hand_off():
    """Every scheduled YouTube post of a Muse channel goes to Muse at once; Muse schedules it in Studio."""
    now = time.time()
    rows = db.query("SELECT p.*, a.handle, a.data AS acc_data FROM posts p JOIN accounts a ON a.id=p.account_id "
                    "WHERE p.status='scheduled' AND p.platform='youtube' AND COALESCE(p.hold_until, 0) <= ? "
                    "ORDER BY p.scheduled_at", (now,))
    room = MUSE_DAILY - len(db.query("SELECT id FROM posts WHERE platform='youtube' AND status IN ('handed', 'posted') "
                                     "AND handed_at > ?", (now - 86400,)))
    if room <= 0:
        return False                      # wait for the 24 h window to free up; the loop checks again later
    batch = [r for r in rows if json.loads(r.get("acc_data") or "{}").get("via") == "muse"][:min(MUSE_BATCH, room)]
    if not batch:
        return False
    items = []
    for p in batch:
        clip = db.get("clips", p["clip_id"])
        if not clip or not clip.get("file"):
            db.update("posts", p["id"], status="failed", error="Clip không còn tồn tại")
            continue
        db.update("posts", p["id"], status="posting")
        items.append({"post_id": p["id"], "file": clip["file"], "title": clip["title"] or "", "caption": p["caption"] or "",
                      "handle": p["handle"], "scheduled_at": p["scheduled_at"]})
    if not items:
        return True
    try:
        muse.hand_off(items)
        for it in items:
            db.update("posts", it["post_id"], status="handed", handed_at=time.time(), error=None)
    except Exception as e:  # noqa: BLE001
        log.error("muse hand-off failed\n%s", traceback.format_exc())
        for it in items:
            db.update("posts", it["post_id"], status="failed", error=f"Không giao được cho Muse: {str(e)[:300]}")
    return True


def _hold_all_muse():
    """YouTube said 'daily limit': pause every waiting YouTube post until the oldest upload leaves the 24 h window."""
    now = time.time()
    oldest = db.query("SELECT MIN(handed_at) t FROM posts WHERE platform='youtube' AND status IN ('handed','posted') "
                      "AND handed_at > ?", (now - 86400,))[0]["t"]
    until = (oldest + 86400 + 900) if oldest else now + 6 * 3600
    db.execute("UPDATE posts SET hold_until=? WHERE platform='youtube' AND status='scheduled' "
               "AND COALESCE(hold_until, 0) < ?", (until, until))


def _muse_poll():
    handed = db.query("SELECT id, handed_at FROM posts WHERE status='handed'")
    if not handed:
        return
    try:
        res = muse.poll([p["id"] for p in handed])
    except Exception as e:  # noqa: BLE001
        log.warning("muse poll failed: %s", e)
        return
    for p in handed:
        if p["id"] in res:
            kind, val = res[p["id"]]
            if kind == "posted":
                db.update("posts", p["id"], status="posted", url=val, posted_at=time.time(), error=None)
            elif any(w in val.lower() for w in LIMIT_WORDS):   # YouTube daily cap: retry later, not a real failure
                db.update("posts", p["id"], status="scheduled", error=f"Chờ hạn mức tải lên YouTube, tự gửi lại: {val[:120]}")
                _hold_all_muse()
            else:
                db.update("posts", p["id"], status="failed", error=f"Muse: {val}")
        elif time.time() - (p["handed_at"] or 0) > MUSE_WAIT:
            db.update("posts", p["id"], status="failed", error="Muse chưa trả lời sau 6 giờ, xem thread Muse")


def _post_loop():
    last_poll = 0.0
    while True:
        if _muse_hand_off():
            continue
        if time.time() - last_poll > 60:
            _muse_poll()
            last_poll = time.time()
        due = [p for p in db.query("SELECT p.*, a.data AS acc_data FROM posts p LEFT JOIN accounts a ON a.id=p.account_id "
                                   "WHERE p.status='scheduled' AND p.scheduled_at<=? ORDER BY p.scheduled_at", (time.time(),))
               if json.loads(p.get("acc_data") or "{}").get("via") != "muse"][:1]   # Muse posts only go through hand-off
        if not due:
            _post_wake.wait(20)
            _post_wake.clear()
            continue
        p = due[0]
        db.update("posts", p["id"], status="posting")
        try:
            url = post_one(p)
            db.update("posts", p["id"], status="posted", url=url, posted_at=time.time(), error=None)
        except Exception as e:  # noqa: BLE001
            log.error("post %s failed\n%s", p["id"], traceback.format_exc())
            db.update("posts", p["id"], status="failed", error=str(e)[:400])


def _prefetch_loop():
    """While a job renders, download the next queued job's source (network only, no GPU)."""
    import json as _json
    import shutil
    from .config import JOBS
    from .pipeline import fetch
    while True:
        time.sleep(20)
        cur = state.get("current") or {}
        if cur.get("kind") != "job":
            continue
        nxt = db.query("SELECT * FROM jobs WHERE status='queued' AND id<>? ORDER BY created LIMIT 1", (cur["id"],))
        if not nxt:
            continue
        j = nxt[0]
        d = JOBS / j["id"]
        if (d / "source.mp4").exists() or shutil.disk_usage(JOBS).free < 8 * 2**30:
            continue
        try:
            d.mkdir(parents=True, exist_ok=True)
            info_file = d / "info.json"
            if info_file.exists():
                info = _json.loads(info_file.read_text(encoding="utf-8"))
            else:
                info = fetch.probe(j["url"])
                info_file.write_text(_json.dumps(info, ensure_ascii=False), encoding="utf-8")
            fetch.download(j["url"], d, j["start"], j["end"], info.get("duration"))
            log.info("prefetched %s", j["id"])
        except Exception as e:  # noqa: BLE001 - the job will simply download it itself
            log.warning("prefetch %s failed: %s", j["id"], e)
            time.sleep(300)


DRIVE_MIN_SCORE = 80      # Drive has ~1 GB free: only the strongest clips


def _drive_loop():
    """Every finished clip worth posting goes to the owner's Drive (folder ClipForge GTA) as soon as it is ready."""
    import re
    import shutil
    import tempfile
    from pathlib import Path
    while True:
        rows = [c for c in db.query("SELECT c.id, c.file, c.title, c.score, c.drive_want, j.options FROM clips c JOIN jobs j ON j.id=c.job_id WHERE c.status='ready' "
                                    "AND c.drive_at IS NULL AND c.drive_error IS NULL AND (c.score>=? OR c.drive_want=1) AND c.file IS NOT NULL ORDER BY c.created", (DRIVE_MIN_SCORE,))
                if c["drive_want"] or (c["options"] or {}).get("drive", True)][:1]
        if not rows:
            time.sleep(30)
            continue
        c = rows[0]
        try:
            tmp = Path(tempfile.mkdtemp(prefix="cfdrive-"))
            name = f"{c['score']} - {re.sub(r'[\\/:*?\"<>|]+', '', c['title']).strip()[:90] or c['id']}.mp4"
            shutil.copy(c["file"], tmp / name)
            drive.upload(tmp / name)
            db.update("clips", c["id"], drive_at=time.time())
            shutil.rmtree(tmp, ignore_errors=True)
        except drive.DriveError as e:      # not signed in / Chrome closed: try again later, do not mark the clip
            log.warning("drive: %s", e)
            time.sleep(120)
        except Exception as e:  # noqa: BLE001
            log.error("drive upload %s failed\n%s", c["id"], traceback.format_exc())
            db.update("clips", c["id"], drive_error=str(e)[:300])


def queue_drive(clip_id):
    db.update("clips", clip_id, drive_want=1, drive_at=None, drive_error=None)


def wake_poster():
    _post_wake.set()


def sync_muse_channels(ask):
    """Channels Muse manages -> YouTube accounts (platform youtube, data.via = muse)."""
    def go():
        try:
            rows = muse.channels(ask=ask)
            state["muse_sync"] = {"status": "ok", "count": len(rows), "at": time.time()}
        except Exception as e:  # noqa: BLE001
            log.error("muse sync failed\n%s", traceback.format_exc())
            state["muse_sync"] = {"status": "error", "error": str(e)[:300], "at": time.time()}
            return
        have = {a["handle"]: a for a in db.query("SELECT * FROM accounts WHERE platform='youtube'")}
        for h, a in have.items():           # channels ClipForge must not post to
            if (a.get("data") or {}).get("via") == "muse" and h not in MUSE_CHANNELS:
                db.execute("DELETE FROM posts WHERE account_id=? AND status='scheduled'", (a["id"],))
                db.delete("accounts", a["id"])
        for r in rows:
            data = {"via": "muse", "topic": r["topic"]}
            if r["handle"] in have:
                db.update("accounts", have[r["handle"]]["id"], name=r["name"], status="ok", data=data)
            else:
                db.insert("accounts", id=db.new_id("acc"), platform="youtube", name=r["name"], handle=r["handle"],
                          status="ok", data=data)
    state["muse_sync"] = {"status": "running", "at": time.time()}
    threading.Thread(target=go, daemon=True).start()


def connect_account(acc_id, platform):
    def go():
        try:
            info = youtube.connect() if platform == "youtube" else tiktok.connect(acc_id)
            db.update("accounts", acc_id, status="ok", name=info["name"], handle=info["handle"], data=info["data"])
        except Exception as e:  # noqa: BLE001
            log.error("connect failed\n%s", traceback.format_exc())
            db.update("accounts", acc_id, status="error", data={"error": str(e)[:400]})
    threading.Thread(target=go, daemon=True).start()


def start():
    for c in db.query("SELECT c.id FROM clips c JOIN jobs j ON j.id=c.job_id WHERE c.status IN ('queued','rendering') AND j.status='done'"):
        queue_rerender(c["id"])                                # a restart must not lose a waiting export
    threading.Thread(target=_heavy_loop, daemon=True, name="heavy").start()
    threading.Thread(target=_post_loop, daemon=True, name="poster").start()
    threading.Thread(target=_drive_loop, daemon=True, name="drive").start()
    threading.Thread(target=_prefetch_loop, daemon=True, name="prefetch").start()
