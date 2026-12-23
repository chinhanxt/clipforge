"""First cut of a clip without anyone touching it: measure the footage, ask the director once, check, repair, render."""
import json
import logging
import subprocess
from pathlib import Path

from .. import db, llm
from ..config import VOICES
from ..pipeline import judge, voice
from . import bank, compile as comp_, direct, picture, project, qc

log = logging.getLogger("clipforge.auto")
TALKY = .55
OLD_CAPTION = {"clean": "cap-soft", "bold": "cap-word", "pill": "cap-pill", "grey": "cap-fill"}


def draft(clip, job, tone="", vo=None, backend=None, stats=None):
    """-> (edit, warning). Works with no AI at all; the director only adds the choices."""
    o = job.get("options") or {}
    f, all_words, lo, hi = project.facts(clip), project.words(clip), clip["start"], clip["end"]
    words = [w for w in all_words if lo <= (w["s"] + w["e"]) / 2 < hi]
    dur = hi - lo
    talky = len({int(w["s"]) for w in words}) / max(1, dur) >= TALKY
    want = picture.OLD.get(job.get("layout"), job.get("layout"))
    layout = want if want in picture.LAYOUTS else picture.best_layout(f, talky)
    if layout == "cam" and not f["cam"] or layout == "duo" and not f["duo"]:
        layout = "fit"
    person = layout == "face" or layout == "fill" and f["face_share"] >= .7 and f["big_face"] >= .12
    styles = direct.pick_styles(tone, talky, bool(f["cam"]) or job["mode"] == "gaming", o.get("style"))
    spoken = project._json(project.JOBS / clip["job_id"] / "transcript.json", {}).get("language", "en")
    lang = job.get("cap_lang") or spoken
    warn, plan = "", {"style": styles[0]["id"], "graphics": [], "cut": [], "fix": {}, "keys": [], "tag": ""}
    if o.get("direct", True):
        try:
            plan.update(direct.direct(clip, words, job.get("title", ""), lang, styles, person, dur, backend, stats, o.get("full", False)))
        except llm.LLMError as e:
            log.warning("director failed: %s", e)
            warn = f"Đạo diễn AI lỗi, dùng bản dựng mặc định: {str(e)[:120]}"
    single = len(styles) == 1 or not o.get("direct", True)
    pace = o.get("tighten", "auto")
    tight = pace is True or pace == "auto" and talky and layout in ("face", "duo", "fill") and not vo
    keep = direct.tighten(words, lo, hi, plan["cut"] if not vo else (), .62 if tight else None) if words else [[lo, hi]]
    gs = [{"id": f"g{i + 1}", **g} for i, g in enumerate(plan["graphics"])] if not vo else []
    edit = {"v": 1, "style": styles[0]["id"] if single else plan["style"], "layout": layout, "crop": None,
            "src": {"offset": project._json(project.folder(clip) / "src.json")["offset"]}, "keep": keep,
            "hook": {"text": plan.get("hook") or clip.get("hook") or "", "tag": plan["tag"]} if o.get("hook", True) else {"text": ""},
            "alt": plan.get("alt", []), "graphics": gs, "captions": {"on": "auto" if o.get("captions", True) else False, "keys": plan["keys"], "fix": plan["fix"]},
            "end": plan.get("end"), "sfx": {"on": o.get("sfx", True)}, "handle": o.get("handle", "")}
    if o.get("caption") in OLD_CAPTION:
        edit["captions"]["block"] = OLD_CAPTION[o["caption"]]
    if vo:
        edit["vo"] = {"file": str(vo), "at": voice.DELAY}
        edit["captions"]["lines"] = _lines(voice.words_of(Path(vo), lo, lang if lang in VOICES else "en"))
    elif lang != spoken and o.get("captions", True) and words:
        lines = _lines(words)
        try:
            tr = judge.translate({"0": [x["text"] for x in lines]}, lang).get("0")
        except judge.LLMError as e:
            tr, warn = None, warn or f"Dịch phụ đề lỗi, giữ phụ đề gốc: {str(e)[:100]}"
        if tr:
            edit["captions"]["lines"] = [{**a, "text": b} for a, b in zip(lines, tr)]
    return edit, warn


def _lines(words):
    gs = comp_.groups([{"w": w["w"], "at": w["s"], "end": w["e"]} for w in words], 7, 42)
    return [{"s": round(g[0]["at"], 2), "e": round(g[-1]["end"], 2), "text": " ".join(w["w"] for w in g)} for g in gs]


def polish(clip, edit):
    """Problems that can be seen before rendering, repaired. -> (edit, repairs, what is left)."""
    words, fixed = project.words(clip), []
    left = []
    for _ in range(2):
        comp = project.build(clip, edit)
        left = qc.speech_checks(edit, words) + qc.layout_checks(comp, project.facts(clip))
        edit, done = qc.fix(edit, words, left)
        fixed += done
        if not done:
            break
    return edit, fixed, [x for x in left if x["kind"] not in ("cut-in", "cut-out") or not fixed]


def finish(clip, progress=None):
    """edit.json -> clips/<nn>.mp4 + .jpg, checked. Used by jobs and by the studio's render button."""
    out = project.folder(clip).parent / f"{clip['idx']:02d}.mp4"
    with project.lock(clip):
        edit = project.load(clip)
        words, notes = project.words(clip), []
        db.update("clips", clip["id"], status="rendering", error=None)
        comp = project.render(clip, out, progress, edit)
        notes += qc.file_checks(out, comp["dur"])
        jpg, tmp = out.with_suffix(".jpg"), out.with_suffix(".tmp.jpg")
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{min(1.1, comp['dur'] / 2):.2f}", "-i", str(out), "-frames:v", "1", "-vf", "scale=540:-2", "-q:v", "3", str(tmp)], capture_output=True)
        if r.returncode == 0:
            tmp.replace(jpg)
        lo, hi = edit["keep"][0][0], edit["keep"][-1][1]
        db.update("clips", clip["id"], status="ready", file=str(out), thumb=str(jpg), start=lo, end=hi, layout=edit["layout"], layout_used=edit["layout"], secs=comp["dur"],
                  rendered=edit.get("rev", 0), qc=json.dumps(notes, ensure_ascii=False), transcript=" ".join(w["w"] for w in words if lo <= w["s"] < hi))
    return out, notes


def upgrade(clip, job):
    """A clip made by the first engine gets a project folder; its footage is fetched again if needed."""
    ensure_source(clip, job)
    if not project.load(clip):
        edit, _ = draft({**clip}, {**job, "options": {**(job.get("options") or {}), "style": None}})
        if clip.get("hook"):
            edit["hook"]["text"] = clip["hook"]
        project.save(clip, edit, "Bản dựng đầu tiên", "Đạo diễn")


def ensure_source(clip, job, progress=None):
    d = project.folder(clip)
    if (d / "src.mp4").exists():
        return
    from ..pipeline import run  # noqa: PLC0415
    folder = project.JOBS / job["id"]
    had = (folder / "source.mp4").exists()
    src = run._source(job, folder)
    if d.joinpath("src.json").exists():                        # same seconds as before, so edit.json still fits
        old = project._json(d / "src.json")
        clip = {**clip, "start": old["offset"] + (project.PAD if old["offset"] > 0 else min(project.PAD, clip["start"])), "end": old["offset"] + old["dur"] - project.PAD}
    others = [c for c in db.query("SELECT * FROM clips WHERE job_id=?", (job["id"],)) if c["id"] != clip["id"]]
    project.cut_source(clip, src, project.duration(src))
    if not had and not any(c["status"] in ("queued", "rendering") for c in others) and job["status"] != "running":
        src.unlink(missing_ok=True)


def make_room(least=2.5):
    """Disk guard: footage of the oldest finished clips goes first (it can be fetched again)."""
    import shutil
    files = sorted((p for p in project.JOBS.glob("*/clips/*/src.mp4")), key=lambda p: p.stat().st_mtime)
    while files and shutil.disk_usage(project.JOBS).free < least * 2 ** 30:
        d = files.pop(0).parent
        for n in ("src.mp4", "matte.mp4", "matte.json", "proxy.mp4", "proxy.json"):
            (d / n).unlink(missing_ok=True)
