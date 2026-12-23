"""Template bank: templates/{layouts,captions,hooks}/<id>.json.

Drop a new JSON file in the right folder and restart; Claude sees it in the catalog and can pick it.
Each template carries human/AI-facing text (name, description, use_when, modes) and render params.
"""
import json
import logging
import subprocess
from pathlib import Path

from .config import DATA, FONTS, ROOT

log = logging.getLogger("clipforge.templates")
BANK = ROOT / "templates"
PREVIEWS = DATA / "previews"
KINDS = {"layout": "layouts", "caption": "captions", "hook": "hooks"}
ENGINES = {"face", "speaker_split", "split", "fit", "fill"}
DEFAULTS = {
    "layout": {"auto": "fit-blur", "podcast": "face-track", "gaming": "cam-top", "sports": "fit-blur"},
    "caption": {"auto": "karaoke-yellow", "podcast": "clean-white", "gaming": "karaoke-yellow", "sports": "karaoke-green"},
    "hook": {"auto": "white-box", "podcast": "white-box", "gaming": "white-box", "sports": "white-box"},
}
# layout ids used by jobs created before the bank existed
LEGACY_LAYOUT = {"face": "face-track", "split": "cam-top", "speaker_split": "speaker-split",
                 "fit": "fit-blur", "fill": "center-fill"}

_bank = {}


def _validate(kind, t, path):
    for k in ("id", "name", "description", "use_when", "modes"):
        if not t.get(k):
            raise ValueError(f"{path}: thiếu '{k}'")
    if t["id"] != path.stem:
        raise ValueError(f"{path}: id '{t['id']}' phải trùng tên file")
    if kind == "layout" and t.get("engine") not in ENGINES:
        raise ValueError(f"{path}: engine phải là một trong {sorted(ENGINES)}")
    if kind in ("caption", "hook") and not isinstance(t.get("style"), dict):
        raise ValueError(f"{path}: thiếu 'style'")


def load():
    bank = {}
    for kind, folder in KINDS.items():
        bank[kind] = {}
        for p in sorted((BANK / folder).glob("*.json")):
            try:
                t = json.loads(p.read_text(encoding="utf-8"))
                _validate(kind, t, p)
                t["kind"] = kind
                bank[kind][t["id"]] = t
            except (ValueError, json.JSONDecodeError) as e:
                log.error("bỏ qua mẫu lỗi: %s", e)
    for kind, per_mode in DEFAULTS.items():
        for mode, tid in per_mode.items():
            if tid not in bank[kind]:
                raise RuntimeError(f"thiếu mẫu mặc định {kind}/{tid}")
    _bank.clear()
    _bank.update(bank)
    return bank


def bank():
    if not _bank:
        load()
    return _bank


def get(kind, tid, mode="podcast"):
    """Template by id; unknown/empty/auto ids resolve to the mode default."""
    items = bank()[kind]
    if kind == "layout":
        tid = LEGACY_LAYOUT.get(tid, tid)
    return items.get(tid) or items[DEFAULTS[kind][mode]]


def for_mode(kind, mode):
    """'auto' (any topic) may use every template; a preset only the ones made for it."""
    return [t for t in bank()[kind].values() if mode == "auto" or mode in t["modes"]]


def valid(kind, tid, mode):
    return any(t["id"] == tid for t in for_mode(kind, mode))


def for_tone(kind, mode, tone):
    """Template for a clip's tone: the mode default if it lists the tone, else the one naming it earliest (then id).
    No match (or no tone) -> mode default. Templates with an empty "tones" list are manual-only."""
    best = None
    for t in for_mode(kind, mode):
        tones = t.get("tones") or []
        if tone in tones:
            key = (t["id"] != DEFAULTS[kind][mode], tones.index(tone), t["id"])
            if best is None or key < best[0]:
                best = (key, t["id"])
    return best[1] if best else DEFAULTS[kind][mode]


def public():
    """Bank for the web UI (without render internals the UI does not need)."""
    out = {}
    for kind, items in bank().items():
        out[kind] = [{k: t.get(k) for k in ("id", "name", "description", "use_when", "modes", "engine", "params", "style", "tones")}
                     | {"preview": f"/previews/{kind}-{t['id']}.png" if kind != "layout" else None}
                     for t in items.values()]
    out["defaults"] = DEFAULTS
    return out


SAMPLE = {"vi": ["ĐÂY LÀ", "CÂU PHỤ", "ĐỀ MẪU"], "hook": "Câu hook mẫu cho clip"}


def build_previews(force=False):
    """540px-wide PNG strip per caption and hook template, rendered with the real ASS code on a neutral frame."""
    from .pipeline import render
    PREVIEWS.mkdir(parents=True, exist_ok=True)
    words = []
    t = 0.0
    for w in "Đây là câu phụ đề mẫu cho clip".split():
        words.append({"w": w, "s": t, "e": t + 0.3})
        t += 0.32
    groups = render.caption_groups(words, 0, 10, size=3)
    jobs = []
    for tid, tpl in bank()["caption"].items():
        g = render.caption_groups(words, 0, 10, size=tpl["style"].get("words", 3))
        jobs.append((f"caption-{tid}", render.build_ass(g, 960, tpl, None, "", None, True), 0.40, 810, 300))
    for tid, tpl in bank()["hook"].items():
        y0 = 20 if tpl["style"].get("position", "top") == "top" else 480
        jobs.append((f"hook-{tid}", render.build_ass(groups, 960, None, tpl, SAMPLE["hook"], None, False), 1.0, y0, 420))
    fdir = str(FONTS).replace(":", "\\:")
    for name, ass, at, y0, h in jobs:
        png = PREVIEWS / f"{name}.png"
        if png.exists() and not force:
            continue
        f = PREVIEWS / f"{name}.ass"
        f.write_text(ass, encoding="utf-8")
        sub = str(f).replace(":", "\\:").replace("'", "\\'")
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=0x10133a:s=1080x1920:d=2",
                            "-vf", f"subtitles='{sub}':fontsdir='{fdir}',crop=1080:{h}:0:{y0},scale=540:-2", "-ss", str(at),
                            "-frames:v", "1", str(png)], capture_output=True, text=True)
        f.unlink(missing_ok=True)
        if r.returncode != 0:
            log.error("preview %s: %s", name, r.stderr[-200:])
