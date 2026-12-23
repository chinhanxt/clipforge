"""Autopilot: watches sources, makes a few clips a day, checks them and hands them on. Off until the owner turns it on.

Settings and memory live in data/autopilot.json. It only ever does what the web page could do: it creates normal jobs,
reads their results, and files normal posts. Styles that earn more views are picked more often."""
import json
import logging
import random
import shutil
import subprocess
import threading
import time

from . import db, studio, worker
from .config import DATA, JOBS
from .edit import bank
from .pipeline import fetch

log = logging.getLogger("clipforge.autopilot")
FILE = DATA / "autopilot.json"
DEFAULT = {"on": False, "sources": [], "match": "", "per_day": 3, "min_score": 80, "length": "30to60", "style": "auto", "full": False, "deliver": "keep", "channel": "", "times": ["20:00", "22:00", "23:30"],
           "seen": [], "log": [], "views": {}}
SETTINGS_KEYS = ("on", "sources", "match", "per_day", "min_score", "length", "style", "full", "deliver", "channel", "times")
_lock, _wake = threading.RLock(), threading.Event()
now = {"doing": ""}


def load():
    try:
        return {**DEFAULT, **json.loads(FILE.read_text(encoding="utf-8"))}
    except (OSError, ValueError):
        return dict(DEFAULT)


def _store(**ch):
    with _lock:
        s = {**load(), **ch}
        tmp = FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(FILE)
    return s


def save(ch):
    ch = {k: v for k, v in ch.items() if k in SETTINGS_KEYS}
    if "sources" in ch:
        ch["sources"] = [{"url": s, "name": ""} if isinstance(s, str) else {"url": s["url"], "name": s.get("name", "")} for s in ch["sources"]]
    if ch.get("deliver", "keep") not in ("keep", "drive", "post"):
        raise studio.Problem("deliver phải là keep, drive hoặc post")
    s = _store(**ch)
    if s["on"] and not s["sources"]:
        _store(on=False)
        raise studio.Problem("Thêm ít nhất một nguồn trước khi bật")
    if s["on"] and s["deliver"] == "post" and not db.get("accounts", s["channel"]):
        _store(on=False)
        raise studio.Problem("Chọn kênh để đăng trước khi bật")
    _wake.set()
    return status()


def note(text, job=""):
    log.info(text)
    _store(log=([{"at": time.time(), "text": text, "job": job}] + load()["log"])[:60])
    studio.tell(type="autopilot")


def status():
    s = load()
    return {**{k: s[k] for k in SETTINGS_KEYS}, "log": s["log"][:20], "today": _today(), "doing": now["doing"], "styles": ranking(s)}


def _today():
    midnight = time.mktime(time.strptime(time.strftime("%Y-%m-%d"), "%Y-%m-%d"))
    return db.query("SELECT COUNT(*) n FROM clips c JOIN jobs j ON j.id=c.job_id WHERE j.options LIKE '%\"autopilot\": true%' AND c.status='ready' AND c.created>=?", (midnight,))[0]["n"]


def latest(url, n=8):
    """Newest videos of a channel, playlist or search; a plain video link is itself."""
    if "/@" in url and url.rstrip("/").count("/") == 3:
        url = url.rstrip("/") + "/videos"
    out = fetch._run(fetch._ytdlp()[:-3] + ["--js-runtimes", "node", "--flat-playlist", "--playlist-end", str(n), "-J", url], timeout=120)
    d = json.loads(out)
    return [{"id": e["id"], "url": e.get("url") or e.get("webpage_url"), "title": e.get("title") or "", "dur": e.get("duration") or 0, "live": e.get("live_status") in ("is_live", "is_upcoming")}
            for e in (d.get("entries") or [d]) if e and e.get("id")]


def ranking(s=None):
    """Average views per style from posted clips: {style: {"n", "views"}}."""
    got = {}
    for v in (s or load())["views"].values():
        g = got.setdefault(v["style"], {"n": 0, "views": 0})
        g["n"] += 1
        g["views"] += v["views"]
    return {k: {"n": g["n"], "views": round(g["views"] / g["n"])} for k, g in sorted(got.items(), key=lambda x: -x[1]["views"] / x[1]["n"])}


def learned_style(s):
    """"" lets the director choose. With enough evidence, 2 of 3 jobs take the best style."""
    r = {k: v for k, v in ranking(s).items() if v["n"] >= 3 and k in bank.styles()}
    return next(iter(r)) if len(r) >= 2 and random.random() < .66 else ""


def count_views():
    s = load()
    rows = db.query("SELECT p.id, p.url, c.style FROM posts p JOIN clips c ON c.id=p.clip_id WHERE p.status='posted' AND p.url LIKE 'http%' AND c.style IS NOT NULL ORDER BY p.posted_at DESC LIMIT 20")
    views = dict(s["views"])
    for p in rows:
        try:
            views[p["id"]] = {"style": p["style"], "views": int(fetch.probe(p["url"]).get("views") or 0)}
        except Exception as e:  # noqa: BLE001 - private or not out yet
            log.info("views of %s: %s", p["url"], e)
    _store(views=views)


def next_slot(times, account):
    """First free posting time from now on."""
    taken = {round(p["scheduled_at"] / 60) for p in db.query("SELECT scheduled_at FROM posts WHERE account_id=? AND scheduled_at>?", (account, time.time()))}
    for day in range(60):
        base = time.localtime(time.time() + day * 86400)
        for hm in sorted(times):
            h, m = map(int, hm.split(":"))
            t = time.mktime((base.tm_year, base.tm_mon, base.tm_mday, h, m, 0, 0, 0, -1))
            if t > time.time() + 3600 and round(t / 60) not in taken:
                return t
    return None


def _deliver(job, s):
    clips = [c for c in db.query("SELECT * FROM clips WHERE job_id=? AND status='ready' ORDER BY score DESC", (job["id"],))]
    good = [c for c in clips if c["score"] >= s["min_score"] and not any(f["level"] == "bad" for f in c.get("qc") or [])]
    if s["deliver"] == "drive":
        for c in good:
            worker.queue_drive(c["id"])
    elif s["deliver"] == "post":
        acc = db.get("accounts", s["channel"])
        for c in good if acc and acc["status"] == "ok" else []:
            at = next_slot(s["times"], acc["id"])
            db.insert("posts", id=db.new_id("post"), clip_id=c["id"], account_id=acc["id"], platform=acc["platform"], caption=c["caption"] or c["title"], scheduled_at=at, status="scheduled")
        worker.wake_poster()
    where = {"keep": "giữ trong thư viện", "drive": "gửi lên Drive", "post": "đã xếp lịch đăng"}[s["deliver"]]
    note(f"{job['title'][:60]}: {len(good)}/{len(clips)} clip đạt, {where}" if clips else f"{job['title'][:60]}: không có clip nào ra lò", job["id"])


def step():
    """One look around. Returns seconds to sleep."""
    s = load()
    mine = db.query("SELECT * FROM jobs WHERE options LIKE '%\"autopilot\": true%' ORDER BY created DESC LIMIT 20")
    for j in mine:
        if j["status"] in ("done", "failed") and not j["options"].get("delivered"):
            db.update("jobs", j["id"], options={**j["options"], "delivered": True})
            _deliver(j, s) if j["status"] == "done" else note(f"{j['title'][:60]}: hỏng ({(j['error'] or '')[:80]})", j["id"])
    if any(j["status"] in ("queued", "running") for j in mine):
        return 60
    if _today() >= s["per_day"]:
        return 1800
    if shutil.disk_usage(JOBS).free < 4 * 2 ** 30:
        now["doing"] = "Ổ đĩa còn dưới 4 GB, tạm dừng tìm nguồn"
        return 1800
    for src in s["sources"]:
        now["doing"] = f"Đang xem {src['name'] or src['url']}"
        try:
            found = latest(src["url"])
        except (fetch.FetchError, ValueError, subprocess.TimeoutExpired) as e:
            log.warning("source %s: %s", src["url"], e)
            continue
        for v in found:
            words = [w.strip().lower() for w in s["match"].split(",") if w.strip()]
            if v["id"] in s["seen"] or v["live"] or v["dur"] and v["dur"] < 150 or words and not any(w in v["title"].lower() for w in words):
                continue
            from .app import JobIn, create_job  # noqa: PLC0415
            _store(seen=(s["seen"] + [v["id"]])[-800:])
            style = s["style"] if s["style"] != "auto" else learned_style(s) or "auto"
            try:
                j = create_job(JobIn(url=v["url"], length=s["length"], max_clips=max(1, min(12, s["per_day"] - _today())), style=style, full=s["full"], drive=False))
            except Exception as e:  # noqa: BLE001
                log.warning("cannot use %s: %s", v["url"], getattr(e, "detail", e))
                return 30
            db.update("jobs", j["id"], options={**j["options"], "autopilot": True})
            note(f"Bắt đầu: {v['title'][:80]}", j["id"])
            now["doing"] = f"Đang làm {v['title'][:60]}"
            return 60
    now["doing"] = "Chưa có video mới"
    return 1800


def _loop():
    counted = 0.0
    while True:
        wait = 3600
        if load()["on"]:
            try:
                wait = step()
                if time.time() - counted > 6 * 3600:
                    counted = time.time()
                    count_views()
            except Exception:  # noqa: BLE001
                log.exception("autopilot")
                wait = 900
        else:
            now["doing"] = ""
        _wake.wait(wait)
        _wake.clear()


def start():
    threading.Thread(target=_loop, daemon=True, name="autopilot").start()
