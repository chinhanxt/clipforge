"""Source lookup and download (yt-dlp): YouTube, Twitch, Kick, Vimeo or a direct file link."""
import json
import re
import time
import math
import subprocess
import threading
import sys
from pathlib import Path

from ..config import MAX_WINDOW


class FetchError(RuntimeError):
    pass


def _ytdlp():
    return [sys.executable, "-m", "yt_dlp", "--no-warnings", "--no-progress", "--no-playlist", "--js-runtimes", "node"]


BOT_WAIT = (90, 300, 900)   # YouTube's "confirm you're not a bot" wall is per-IP and short-lived: wait it out


def _run(cmd, timeout=None):
    for wait in (*BOT_WAIT, None):
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        if r.returncode == 0:
            return r.stdout
        tail = (r.stderr or r.stdout or "").strip().splitlines()[-3:]
        if wait is None or "not a bot" not in " ".join(tail):
            raise FetchError(" ".join(tail)[:400] or f"exit {r.returncode}")
        time.sleep(wait)


def local(url):
    """A video file on this machine (uploaded in the web UI or given to the CLI)."""
    return str(url).startswith("/") and Path(url).is_file()


def probe(url):
    """Metadata for the create form: title, duration, thumbnail, heatmap (60 bins, 0..1)."""
    if local(url):
        d = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", url], capture_output=True, text=True).stdout or "{}")
        return {"url": url, "title": re.sub(r"^\d{10}-", "", Path(url).stem), "channel": "", "duration": float(d.get("format", {}).get("duration") or 0), "thumb": "", "views": None, "is_live": False,
                "was_live": False, "language": "", "heatmap": [], "extractor": "local", "_raw_heatmap": [], "_chapters": []}
    info = json.loads(_run(_ytdlp() + ["-J", url], timeout=90))
    dur = float(info.get("duration") or 0)
    bins = [0.0] * 60
    for h in info.get("heatmap") or []:
        if dur <= 0:
            break
        a = int(h["start_time"] / dur * 60)
        b = max(a + 1, int(math.ceil(h["end_time"] / dur * 60)))
        for i in range(a, min(b, 60)):
            bins[i] = max(bins[i], float(h["value"]))
    return {
        "url": info.get("webpage_url") or url,
        "title": info.get("title") or "",
        "channel": info.get("channel") or info.get("uploader") or "",
        "duration": dur,
        "thumb": info.get("thumbnail") or "",
        "views": info.get("view_count"),
        "is_live": bool(info.get("is_live")),
        "was_live": bool(info.get("was_live")),
        "language": info.get("language") or "",
        "heatmap": bins if any(bins) else [],
        "extractor": info.get("extractor_key") or "",
        "_raw_heatmap": info.get("heatmap") or [],
        "_chapters": [{"start": float(c.get("start_time") or 0), "title": c.get("title") or ""} for c in info.get("chapters") or []],
    }


def _has_video(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_type",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    return "video" in r.stdout


_locks = {}
_locks_guard = threading.Lock()


def _lock(job_dir):
    with _locks_guard:
        return _locks.setdefault(str(job_dir), threading.Lock())


def download(url, job_dir: Path, start, end, duration=None):
    with _lock(job_dir):     # the prefetcher may be fetching this same job right now: wait for it, then reuse
        return _download(url, job_dir, start, end, duration)


def _download(url, job_dir: Path, start, end, duration=None):
    """[start, end] at <=1080p -> job_dir/source.mp4 (times inside the file start at 0).

    The whole video is downloaded with 8 parallel connections (YouTube throttles single-stream
    section downloads to ~1x real time), then the window is cut locally by stream copy."""
    job_dir.mkdir(parents=True, exist_ok=True)
    out = job_dir / "source.mp4"
    if out.exists() and out.stat().st_size > 0:
        return out
    end = min(end, start + MAX_WINDOW)
    full = job_dir / "full.mp4"
    if local(url):
        if not _has_video(Path(url)):
            raise FetchError("File không có hình")
        if start <= .5 and (not duration or end >= duration - .5):
            out.symlink_to(url)
            return out
        full.symlink_to(url)
    if not full.exists():
        _run(_ytdlp() + [
            "-N", "8", "-f", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/bv*[height<=1080]+ba/b[height<=1080][vcodec!=none]",
            "--merge-output-format", "mp4", "-o", str(job_dir / "full.%(ext)s"), url,
        ])
    if not full.exists():
        raise FetchError("yt-dlp không ghi ra file video")
    if not _has_video(full):
        full.unlink()
        raise FetchError("Nguồn chỉ có tiếng, không có hình (YouTube không trả định dạng video).")
    whole = start <= 0.5 and (not duration or end >= duration - 0.5)
    if whole:
        full.rename(out)
        return out
    tmp = job_dir / "source.part.mp4"
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{start:.3f}", "-to", f"{end:.3f}", "-i", str(full),
                        "-map", "0:v:0", "-map", "0:a:0?", "-c", "copy", "-avoid_negative_ts", "make_zero",
                        "-movflags", "+faststart", str(tmp)], capture_output=True, text=True)
    if r.returncode != 0:
        raise FetchError(f"Cắt đoạn lỗi: {r.stderr[-300:]}")
    tmp.rename(out)
    full.unlink()
    return out


def download_chat(url, job_dir: Path):
    """YouTube live-chat replay -> job_dir/chat.live_chat.json (best effort, empty when unavailable)."""
    try:
        _run(_ytdlp() + ["--skip-download", "--write-subs", "--sub-langs", "live_chat",
                         "-o", str(job_dir / "chat"), url], timeout=1800)
    except (FetchError, subprocess.TimeoutExpired):
        return None
    return next(job_dir.glob("chat*.live_chat.json"), None)


def chat_series(chat_file, offset, n):
    """Messages per second for the downloaded window (index 0 = window start)."""
    import re
    hype = re.compile(r"(LMAO|LOL|KEKW|OMEGALUL|\bW+\b|CLIP|NO WAY|HOLY|GOAL|💀|😂|🔥|😭)", re.I)
    c = [0.0] * n
    if not chat_file:
        return c
    for line in Path(chat_file).read_text(encoding="utf-8", errors="ignore").splitlines():
        try:
            a = json.loads(line)["replayChatItemAction"]
            t = int(a["videoOffsetTimeMsec"]) / 1000 - offset
            txt = json.dumps(a["actions"], ensure_ascii=False)
        except (KeyError, ValueError, TypeError):
            continue
        if 0 <= t < n:
            c[int(t)] += 2 if hype.search(txt) else 1
    return c
