"""A new style from an example video: measure pace, colours and captions, let the AI name the feel, assemble it from our own parts."""
import json
import re
import subprocess
import tempfile
import time
import unicodedata
from pathlib import Path

import cv2
import numpy as np

from .. import llm, providers
from ..config import CLAUDE_BIN, CLAUDE_MODEL, DATA
from ..pipeline import fetch
from . import bank, ocr

STYLES = DATA / "styles"
HEX = re.compile(r"#[0-9a-fA-F]{6}$")


def measure(video):
    cap = cv2.VideoCapture(str(video))
    fps, n = cap.get(cv2.CAP_PROP_FPS) or 30, cap.get(cv2.CAP_PROP_FRAME_COUNT)
    dur = min(90, n / fps)
    step, shots, last, vivid, tiles = max(1, round(fps / 6)), [], None, [], []
    marks = {round(dur * (i + .5) / 12 * fps) // step * step for i in range(12)}
    i = 0
    while i < dur * fps:
        ok = cap.grab()
        if not ok:
            break
        if i % step == 0:
            _, f = cap.retrieve()
            small = cv2.resize(f, (90, 160), interpolation=cv2.INTER_AREA)
            hist = cv2.calcHist([cv2.cvtColor(small, cv2.COLOR_BGR2HSV)], [0, 1], None, [24, 16], [0, 180, 0, 256])
            cv2.normalize(hist, hist)
            if last is not None and cv2.compareHist(last, hist, cv2.HISTCMP_BHATTACHARYYA) > .45:
                shots.append(i / fps)
            last = hist
            hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV).reshape(-1, 3)
            vivid.append(small.reshape(-1, 3)[(hsv[:, 1] > 150) & (hsv[:, 2] > 150)][:200])
            if i in marks:
                h = 480
                tiles.append(cv2.resize(f, (round(f.shape[1] * h / f.shape[0]), h), interpolation=cv2.INTER_AREA))
        i += 1
    cap.release()
    px = np.concatenate(vivid).astype(np.float32) if vivid and sum(map(len, vivid)) > 60 else np.zeros((0, 3), np.float32)
    colours = []
    if len(px):
        _, lab, cen = cv2.kmeans(px, min(4, len(px)), None, (3, 20, 1.0), 3, cv2.KMEANS_PP_CENTERS)
        colours = ["#%02X%02X%02X" % tuple(int(v) for v in cen[k][::-1]) for k in np.argsort(-np.bincount(lab.ravel(), minlength=len(cen)))]
    text = ocr.burned_in(video, dur)["captions"]
    return {"seconds": round(dur, 1), "cuts_per_minute": round(len(shots) / dur * 60, 1), "vivid_colours": colours, "captions_between": text["y"] if text else None}, tiles


def _see(prompt, sheet, timeout=180):
    """Claude looks at the picture; it can read that one file and nothing else."""
    out = providers.cli([CLAUDE_BIN, "-p", "--model", CLAUDE_MODEL, "--output-format", "json", "--tools", "Read", "--allowedTools", "Read", "--strict-mcp-config", "--setting-sources", "", "--disable-slash-commands",
                         "--no-session-persistence"], prompt, providers.claude_env(), str(sheet.parent), timeout, "Claude")
    return llm.salvage(json.loads(out).get("result", "")) or {}


def make(video, name=""):
    with tempfile.TemporaryDirectory(prefix="cfclone-") as d:
        d = Path(d)
        if fetch.local(video):
            src = Path(video)
        else:
            fetch._run(fetch._ytdlp() + ["-f", "bv*[height<=720][ext=mp4]/b[height<=720]/bv*", "-o", str(d / "ref.%(ext)s"), video], timeout=600)
            src = next(d.glob("ref.*"))
        facts, tiles = measure(src)
        if len(tiles) < 2:
            raise fetch.FetchError("Không đọc được hình của video mẫu")
        w = min(t.shape[1] for t in tiles)
        tiles = [t[:, :w] for t in tiles] + [np.zeros((480, w, 3), np.uint8)] * (-len(tiles) % 6)
        sheet = d / "sheet.jpg"
        cv2.imwrite(str(sheet), np.vstack([np.hstack(tiles[k:k + 6]) for k in range(0, len(tiles), 6)]))
        b, styles = bank.blocks(), bank.styles()
        kinds = lambda k: "\n".join(f"- {x['id']}: {x['what']}" for x in b.values() if x["kind"] == k)  # noqa: E731
        prompt = llm.render("clone", {"facts": facts, "styles": "\n".join(f"- {s['id']}: {s['what']}" for s in styles.values()), "hooks": kinds("hook"), "captions": kinds("caption")})
        try:
            a = _see(prompt, sheet)
        except (providers.ProviderError, ValueError):
            a = {}
    base = json.loads(json.dumps(bank.style(a.get("base") if a.get("base") in styles else "card")))
    col = lambda k, alt: a[k] if HEX.match(str(a.get(k))) else alt  # noqa: E731
    t = base["tokens"]
    t["accent"] = col("accent", (facts["vivid_colours"] or [t["accent"]])[0])
    r, g, bl = (int(t["accent"][i:i + 2], 16) for i in (1, 3, 5))
    t["accent-ink"] = "#0B0B0F" if .299 * r + .587 * g + .114 * bl > 140 else "#FFFFFF"
    t["accent2"], t["paper"], t["paper-ink"] = col("accent2", t.get("accent2", t["accent"])), col("paper", t["paper"]), col("ink", t["paper-ink"])
    if a.get("font") in ("Anton", "Bangers", "Itim", "Paytone One", "Be Vietnam Pro", "Inter", "JetBrains Mono", "Baloo 2", "Bricolage", "Archivo", "Saira", "Playfair", "Newsreader"):
        t["display"], t["dw"] = f"'{a['font']}'", "400" if a["font"] in ("Anton", "Bangers", "Itim", "Paytone One") else "800"
    if a.get("case") in ("uppercase", "none"):
        t["case"] = a["case"]
    if b.get(a.get("hook"), {}).get("kind") == "hook":
        base["hook"]["block"] = a["hook"]
    if b.get(a.get("caption"), {}).get("kind") == "caption":
        base["captions"] = {"block": a["caption"], "words": base["captions"]["words"]}
    if isinstance(a.get("words"), (int, float)):
        base["captions"]["words"] = int(min(8, max(1, a["words"])))
    if isinstance(a.get("progress"), bool):
        base["progress"] = a["progress"]
    title = bank.clean_text(name or a.get("name"), 40) or "Phong cách riêng"
    slug = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", title.replace("đ", "d").replace("Đ", "D")).encode("ascii", "ignore").decode().lower()).strip("-") or "style"
    sid = f"my-{slug}"
    while sid in styles:
        sid = f"my-{slug}-{int(time.time()) % 10000}"
    base.update(id=sid, name=title, what=str(a.get("what") or base["what"])[:200], mine=True, measured=facts)
    (STYLES / sid).mkdir(parents=True, exist_ok=True)
    (STYLES / sid / "style.json").write_text(json.dumps(base, ensure_ascii=False, indent=1), encoding="utf-8")
    bank.reload()
    return base


def remove(sid):
    p = STYLES / sid / "style.json"
    if p.exists() and sid.startswith("my-"):
        p.unlink()
        p.parent.rmdir()
        bank.reload()
        return True
    return False
