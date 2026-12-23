"""YouTube posting through Muse (muse.ai): Muse manages the channels in its own cloud browser.

ClipForge talks to one Muse chat thread with the owner's muse.ai cookies (data/secrets/muse_cookies.json),
using muse2api's gateway client (no browser). One hand-off message per batch:
  - every clip file is uploaded to Muse's workspace and attached,
  - each clip line carries its post id, channel handle, publish time (Vietnam time), title and description,
  - Muse checks Studio for duplicates, schedules natively in YouTube Studio and answers one line per clip:
        CF <post id> | <link>      or      CF <post id> | LỖI: <reason>
poll() reads those lines back from the thread history.
"""
import asyncio
import base64
import datetime as dt
import json
import os
import re
import sys
import uuid
from pathlib import Path

from ..config import MUSE2API_SRC, MUSE_CHANNELS, MUSE_THREAD, SECRETS

COOKIES = SECRETS / "muse_cookies.json"
THREAD_URL = f"https://muse.ai/thread/{MUSE_THREAD}"
VN = dt.timezone(dt.timedelta(hours=7))
CHUNK = 512 * 1024
FILES_DIR = "workspace/user/files/clipforge/"


class MuseError(RuntimeError):
    pass


def _gateway():
    if str(MUSE2API_SRC) not in sys.path:
        sys.path.insert(0, str(MUSE2API_SRC))
    try:
        from muse2api.drivers.http.gateway import GatewayClient  # noqa: PLC0415
    except ImportError as e:
        raise MuseError(f"Không tìm thấy muse2api ở {MUSE2API_SRC}") from e
    return GatewayClient


def has_cookies():
    return COOKIES.exists()


def save_cookies(raw):
    """Accepts Cookie-Editor / EditThisCookie JSON (list) or a {name: value} dict."""
    data = json.loads(raw) if isinstance(raw, str) else raw
    if isinstance(data, dict):
        data = [{"name": k, "value": v, "domain": ".muse.ai"} for k, v in data.items()]
    if not isinstance(data, list) or not any(c.get("name") == "hatch_sess" for c in data if isinstance(c, dict)):
        raise MuseError("Cookie muse.ai không hợp lệ (thiếu hatch_sess). Xuất cookie khi đang đăng nhập muse.ai.")
    COOKIES.parent.mkdir(parents=True, exist_ok=True)
    COOKIES.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    os.chmod(COOKIES, 0o600)


def _load():
    if not COOKIES.exists():
        raise MuseError("Chưa có cookie muse.ai. Dán cookie ở trang Tài khoản.")
    return json.loads(COOKIES.read_text(encoding="utf-8"))


async def _with_client(fn):
    raw = _load()
    client = _gateway()({c["name"]: c["value"] for c in raw})
    try:
        await client.connect()
    except Exception as e:  # noqa: BLE001
        raise MuseError(f"Không kết nối được Muse (cookie hết hạn?): {e}") from e
    try:
        return await fn(client)
    finally:
        fresh = dict(client.cookies)           # renewed session cookies win
        names = {c["name"] for c in raw}
        for c in raw:
            if c["name"] in fresh:
                c["value"] = fresh[c["name"]]
        raw += [{"name": k, "value": v, "domain": ".muse.ai"} for k, v in fresh.items() if k not in names]
        COOKIES.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
        os.chmod(COOKIES, 0o600)
        await client.close()


async def _send(client, items):
    st = await client.send_chat(MUSE_THREAD, items)
    await client.wait(st, 90)
    client.forget(st)
    ack = st.last or {}
    if st.status not in (None, 200) or ack.get("error") or ack.get("ok") is False:
        raise MuseError(f"Muse từ chối tin nhắn: {str(ack.get('error') or st.status)[:200]}")
    if ack.get("session_id") not in (None, MUSE_THREAD):
        raise MuseError("Muse mở thread mới thay vì thread đã định")
    return ack.get("message_id")


async def _upload(client, path: Path) -> str:
    data = path.read_bytes()
    final = f"{FILES_DIR}{path.parent.parent.name}_{path.name}"
    part = f"{FILES_DIR}.upload-{uuid.uuid4()}.part"
    for i in range(0, max(1, len(data)), CHUNK):
        st, r = await client.fs("write", {"path": part, "data_base64": base64.b64encode(data[i:i + CHUNK]).decode(),
                                          "overwrite": i == 0, "append": i != 0, "create_parent": i == 0})
        if st != 200 or not (isinstance(r, dict) and r.get("ok")):
            raise MuseError(f"Muse không nhận file {path.name} (HTTP {st})")
    st, r = await client.fs("stat", {"path": part})
    if ((r or {}).get("result") or {}).get("size") != len(data):
        raise MuseError(f"File {path.name} tải lên Muse bị thiếu")
    st, r = await client.fs("rename", {"source": part, "destination": final, "create_parent": True, "overwrite": True})
    if st != 200 or not (isinstance(r, dict) and r.get("ok")):
        raise MuseError(f"Muse không lưu được file {path.name}")
    return final


async def _assistant_texts(client):
    for limit in (200, 60):          # a long thread times out on big reads (500 never answers); newest events are enough
        st, data = await client.history(MUSE_THREAD, limit)
        if st == 200:
            break
    if st != 200 or not isinstance(data, dict):
        raise MuseError(f"Không đọc được thread Muse (HTTP {st})")
    out = []
    for e in (data.get("result") or {}).get("chat_events") or []:
        if (e.get("event_name") or e.get("event")) == "message.assistant" and isinstance(e.get("display_text"), str):
            out.append(e["display_text"])
    return out


# ---------- channels ----------
CHANNEL_RE = re.compile(r"^\s*KÊNH\s*\|\s*(.+?)\s*\|\s*(@[\w.\-]+)\s*\|\s*(.*?)\s*$", re.M)
LIST_MSG = ("[ClipForge] Kiểm tra giúp mình kênh ClipForge được phép đăng còn vào được YouTube Studio không. "
            "Chỉ kênh " + ", ".join(MUSE_CHANNELS) + ", không đụng kênh nào khác. Trả lời đúng định dạng, mỗi kênh 1 dòng:\n"
            "KÊNH | <tên kênh> | <@handle> | <chủ đề chính>")


def channels(ask=False, wait_s=420):
    """Channels Muse manages: [{"name", "handle", "topic"}]. ask=True sends a fresh request and waits for the answer."""
    async def go(c):
        if ask:   # history returns a fixed-size window of recent events, so watch the newest answer, not a count
            last = (await _assistant_texts(c) or [""])[-1]
            await _send(c, [{"type": "text", "text": LIST_MSG}])
            for _ in range(wait_s // 10):
                await asyncio.sleep(10)
                texts = await _assistant_texts(c)
                if texts and texts[-1] != last and CHANNEL_RE.search(texts[-1]):
                    break
        texts = await _assistant_texts(c)
        for t in reversed(texts):
            rows = CHANNEL_RE.findall(t)
            if rows:   # only the channels ClipForge is allowed to post to
                return [{"name": n, "handle": h, "topic": tp} for n, h, tp in rows if h in MUSE_CHANNELS]
        return []
    return asyncio.run(_with_client(go))


# ---------- hand-off + results ----------
def _when(ts):
    return dt.datetime.fromtimestamp(ts, VN).strftime("%H:%M %d/%m/%Y")


def hand_off(items):
    """items: [{post_id, file, title, caption, handle, scheduled_at}] -> Muse message id. Uploads files, sends one message."""
    bad = sorted({it["handle"] for it in items if it["handle"] not in MUSE_CHANNELS})
    if bad:
        raise MuseError(f"ClipForge không được đăng lên {', '.join(bad)} (chỉ {', '.join(MUSE_CHANNELS)})")

    async def go(c):
        refs, lines = [], []
        for i, it in enumerate(items, 1):
            path = Path(it["file"])
            if path.stat().st_size > MAX_BYTES:
                raise MuseError(f"{path.name} nặng {path.stat().st_size // 2**20} MB, Muse chỉ nhận dưới 100 MB")
            ws = await _upload(c, path)
            refs.append({"type": "file_ref", "mime_type": "video/mp4", "path": ws, "filename": Path(ws).name})
            title = " ".join(it["title"].split())[:100]
            desc = it["caption"].replace("\n", " / ")
            lines.append(f"{i}) CF {it['post_id']} | file: {Path(ws).name} | kênh: {it['handle']} | lịch: {_when(it['scheduled_at'])}"
                         f" | Tiêu đề: {title} | Mô tả: {desc}")
        text = (f"[ClipForge] Đăng {len(items)} YouTube Shorts. File video đính kèm theo đúng thứ tự dưới đây.\n"
                "- Kiểm trùng trong Studio trước: video nào kênh đã có thì không đăng lại, trả link cũ.\n"
                "- Chỉ đăng lên đúng kênh ghi ở từng dòng. Lên lịch đúng giờ ghi (giờ Việt Nam, GMT+7); giờ đã qua thì đăng ngay.\n"
                "- Tiêu đề và mô tả dùng nguyên văn.\n\n" + "\n".join(lines) +
                "\n\nXong trả lời mỗi clip 1 dòng: CF <mã> | <link>   hoặc   CF <mã> | LỖI: <lý do>")
        return await _send(c, refs + [{"type": "text", "text": text}])
    return asyncio.run(_with_client(go))


RESULT_RE = re.compile(r"CF\s+(post_[0-9a-f]{12})\s*\|\s*([^\n]+)")
LINK_RE = re.compile(r"https?://[^\s)\]>`*\"']+")
MAX_BYTES = 95 * 1024 * 1024          # Muse cuts attachments around 100 MB


def poll(post_ids):
    """-> {post_id: ("posted", url) | ("failed", reason)} for the ids Muse has answered."""
    ids = set(post_ids)

    async def go(c):
        found = {}
        for t in await _assistant_texts(c):
            t = t.replace("`", "").replace("*", "")      # Muse often wraps lines in code / bold markup
            for pid, rest in RESULT_RE.findall(t):
                if pid not in ids:
                    continue
                m = LINK_RE.search(rest)
                if "LỖI" in rest.upper() or not m:
                    found[pid] = ("failed", rest.split(":", 1)[-1].strip()[:300] or "Muse báo lỗi")
                else:
                    found[pid] = ("posted", m.group(0))
        return found
    return asyncio.run(_with_client(go))
