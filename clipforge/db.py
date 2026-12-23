import json
import sqlite3
import threading
import time
import uuid

from .config import DB_PATH

_lock = threading.Lock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs(
  id TEXT PRIMARY KEY, url TEXT, title TEXT, channel TEXT, duration REAL, thumb TEXT,
  mode TEXT, layout TEXT, start REAL, end REAL, length TEXT, max_clips INTEGER,
  lang TEXT, cap_lang TEXT, options TEXT,
  status TEXT, step TEXT, progress INTEGER, error TEXT, created REAL, finished REAL);
CREATE TABLE IF NOT EXISTS clips(
  id TEXT PRIMARY KEY, job_id TEXT, idx INTEGER, start REAL, end REAL,
  title TEXT, hook TEXT, caption TEXT, reason TEXT, topic TEXT, score INTEGER, signals TEXT,
  transcript TEXT, file TEXT, thumb TEXT, status TEXT, error TEXT, created REAL);
CREATE TABLE IF NOT EXISTS accounts(
  id TEXT PRIMARY KEY, platform TEXT, name TEXT, handle TEXT, status TEXT, data TEXT, created REAL);
CREATE TABLE IF NOT EXISTS posts(
  id TEXT PRIMARY KEY, clip_id TEXT, account_id TEXT, platform TEXT, caption TEXT,
  scheduled_at REAL, status TEXT, url TEXT, error TEXT, created REAL, posted_at REAL);
CREATE TABLE IF NOT EXISTS chats(
  id TEXT PRIMARY KEY, title TEXT, clip_id TEXT, session TEXT, model TEXT, created REAL, updated REAL);
"""

JSON_COLS = {"options", "signals", "data", "qc"}


def _conn():
    c = sqlite3.connect(DB_PATH, timeout=30, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c


def init():
    with _lock, _conn() as c:
        c.executescript(SCHEMA)
        have = {r[1] for r in c.execute("PRAGMA table_info(clips)")}
        for col in ("layout", "layout_used", "caption_style", "hook_style", "voiceover", "drive_at", "drive_error", "style", "qc", "tone",
                    "rev INTEGER", "rendered INTEGER", "secs REAL", "progress INTEGER", "drive_want INTEGER"):
            if col.split()[0] not in have:
                c.execute(f"ALTER TABLE clips ADD COLUMN {col if ' ' in col else col + ' TEXT'}")
        have = {r[1] for r in c.execute("PRAGMA table_info(posts)")}
        if "handed_at" not in have:
            c.execute("ALTER TABLE posts ADD COLUMN handed_at REAL")
        if "hold_until" not in have:
            c.execute("ALTER TABLE posts ADD COLUMN hold_until REAL")
        # a crash mid-job leaves it "running": put it back in the queue
        c.execute("UPDATE jobs SET status='queued', step='queued', progress=0 WHERE status='running'")
        c.execute("UPDATE posts SET status='scheduled' WHERE status='posting'")


def new_id(prefix):
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def _row(r):
    if r is None:
        return None
    d = dict(r)
    for k in JSON_COLS & d.keys():
        d[k] = json.loads(d[k]) if d[k] else {}
    return d


def _enc(v):
    return json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v


def insert(table, **row):
    """-> id"""
    row.setdefault("created", time.time())
    cols = ",".join(row)
    q = ",".join("?" for _ in row)
    with _lock, _conn() as c:
        c.execute(f"INSERT INTO {table}({cols}) VALUES({q})", [_enc(v) for v in row.values()])
    return row["id"]


def update(table, id_, **row):
    if not row:
        return
    sets = ",".join(f"{k}=?" for k in row)
    with _lock, _conn() as c:
        c.execute(f"UPDATE {table} SET {sets} WHERE id=?", [_enc(v) for v in row.values()] + [id_])


def get(table, id_):
    with _conn() as c:
        return _row(c.execute(f"SELECT * FROM {table} WHERE id=?", (id_,)).fetchone())


def query(sql, args=()):
    with _conn() as c:
        return [_row(r) for r in c.execute(sql, args).fetchall()]


def delete(table, id_):
    with _lock, _conn() as c:
        c.execute(f"DELETE FROM {table} WHERE id=?", (id_,))


def execute(sql, args=()):
    with _lock, _conn() as c:
        c.execute(sql, args)
