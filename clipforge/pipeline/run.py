"""One job end to end: download -> transcript -> candidate moments -> LLM ranks + writes -> render."""
import json
import logging
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from .. import db, templates
from ..config import JOBS, LENGTHS, MIN_RENDER_SCORE, VOICES
from ..edit import auto, project
from ..llm import current_backend
from . import fetch, judge, render, signals, transcribe, voice

log = logging.getLogger("clipforge.run")


class Cancelled(Exception):
    pass


def job_dir(job_id) -> Path:
    return JOBS / job_id


def _step(job_id, step, progress):
    cur = db.get("jobs", job_id)
    if cur is None or cur["status"] == "cancelled":
        raise Cancelled()
    db.update("jobs", job_id, step=step, progress=int(progress))


def _duration(video):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def _context(words, s0, e0, pad=8.0):
    a, b = max(0.0, s0 - pad), e0 + pad
    lines = transcribe.sentences([w for w in words if a <= w["s"] < b])
    return a, b, "\n".join(f"[{l['s']:.2f}s] {l['text']}" for l in lines) or "(no speech detected)"


def _first_sentence(text, limit=70):
    t = (text or "").strip()
    for stop in ".?!":
        i = t.find(stop)
        if 15 <= i < limit:
            return t[:i + 1]
    return t[:limit].rsplit(" ", 1)[0] + "…" if len(t) > limit else t


def _fallback_copy(c):
    return {"title": _first_sentence(c["text"]) or "Khoảnh khắc nổi bật", "hook": "", "caption": "", "topic": "",
            "reason": "Chọn theo tín hiệu âm thanh, lượt xem lại và chat (AI không viết được phần chữ)."}


def _voiceover(job_id, d, clips, words, cap_lang, title, mode, warn):
    """Narrate the clips where nobody talks. English uses the owner's chosen voice; other languages are skipped
    (a Vietnamese voice is the owner's choice to make)."""
    todo = [(i, c) for i, c in enumerate(clips) if voice.wants_voiceover(words, c["start"], c["end"])]
    if not todo:
        return warn
    add = lambda m: (warn + " · " if warn else "") + m  # noqa: E731
    if cap_lang not in VOICES:
        return add(f"{len(todo)} clip không có lời: chưa có giọng lồng tiếng cho ngôn ngữ '{cap_lang}'")
    _step(job_id, "finding_highlights", 64)
    ask = [{"id": i + 1, "words": voice.target_words(c["end"] - c["start"]),
            "info": f"title: {c.get('title', '')}\nhook: {c.get('hook', '')}\ntopic: {c.get('topic', '')}\n"
                    f"why it is a good moment: {c.get('reason', '')}\nwhat is said in the clip: {c['text'][:500]}"} for i, c in todo]
    try:
        lines = judge.voiceover(ask, cap_lang, title)
    except judge.LLMError as e:
        return add(f"AI viết lời lồng tiếng lỗi: {str(e)[:120]}")
    items = [{"i": i, "text": lines[i + 1], "out": d / "clips" / f"{i + 1:02d}.vo.wav", "max_s": c["end"] - c["start"] - voice.DELAY - 0.6}
             for i, c in todo if i + 1 in lines]
    if not items:
        return add("AI chưa viết được lời lồng tiếng")
    (d / "clips").mkdir(exist_ok=True)
    try:
        voice.synth_many(items, cap_lang)
    except Exception as e:  # noqa: BLE001 - narration is a bonus, never kill the job
        log.warning("voice-over failed: %s", e)
        return add(f"Lồng tiếng lỗi: {str(e)[:120]}")
    for it in items:
        c = clips[it["i"]]
        it["out"].with_suffix(".txt").write_text(it["text"], encoding="utf-8")
        c["voiceover"], c["vo"] = it["text"], it["out"]
    return warn


def pick_style(kind, fixed, chosen, mode):
    """User's fixed choice > template for the clip's tone > mode default."""
    if fixed and fixed not in ("auto", ""):
        return templates.get(kind, fixed, mode)["id"]
    if chosen and templates.valid(kind, chosen, mode):
        return chosen
    return templates.DEFAULTS[kind][mode]


TALKY = 0.55   # 'auto': at least this share of seconds with speech -> cut on sentences


def find_moments(mode, sig, words, dur, n, min_len, max_len, cuts=(), backend=None):
    """Candidate windows, cut by code. Talk (podcast, or 'auto' with dense speech): sentence-aligned;
    action (gaming / sports, or 'auto' with little speech): around signal peaks.
    agy is slow per token, so it gets at most 12 sentence candidates (Claude 24)."""
    if mode == "podcast" or (mode == "auto" and signals.speech_ratio(words, dur) >= TALKY):
        cap = 12 if (backend or current_backend()) == "agy" else 24
        cands = signals.podcast_windows(sig, transcribe.sentences(words), dur, min(cap, n * 3), min_len, max_len, cuts)
    else:
        cands = signals.candidates(sig, words, dur, n * 2, min_len, max_len)
        for c in cands:
            c["text"] = _context(words, c["start"], c["end"], pad=2.0)[2]
    for i, c in enumerate(cands, 1):
        c["id"] = i
        c["signals"] = signals.signal_breakdown(sig, c["start"], c["end"])
    return cands


def choose(mode, cands, n, title, cap_lang, backend=None, stats=None):
    """LLM ranks candidates and writes the text; every failure falls back to signals. -> (clips, warning)."""
    warn = []
    try:
        picks = judge.rank(mode, cands, n, title, backend, stats)
    except judge.LLMError as e:
        log.warning("rank failed: %s", e)
        warn.append(f"AI chọn clip lỗi, dùng tín hiệu thay thế: {str(e)[:140]}")
        top = sorted(cands, key=lambda c: -np.mean(list(c["signals"].values()) or [0]))[:n]
        picks = [{"id": c["id"], "score": int(np.mean(list(c["signals"].values()) or [0])), "tone": ""} for c in top]
    strong = [p for p in picks if p["score"] >= 40] or picks[:max(1, n // 2)]
    by_id = {c["id"]: c for c in cands}
    clips = [{**by_id[p["id"]], "score": p["score"], "tone": p["tone"]} for p in strong]
    texts, failed = judge.copy([{"id": c["id"], "text": c["text"], "tone": c["tone"]} for c in clips], cap_lang, title, backend, stats) \
        if clips else ({}, [])
    if failed:
        warn.append(f"AI viết tiêu đề lỗi ở {len(clips) - len(texts)} clip, dùng câu đầu làm tiêu đề")
    for c in clips:
        c.update(texts.get(c["id"]) or _fallback_copy(c))
    return clips, " · ".join(warn)


def process(job_id):
    job = db.get("jobs", job_id)
    d = job_dir(job_id)
    d.mkdir(parents=True, exist_ok=True)
    mode, n = job["mode"], int(job["max_clips"] or 8)
    min_len, max_len = LENGTHS.get(job["length"], LENGTHS["30to60"])
    opts = job["options"] or {}

    _step(job_id, "fetching_video", 2)
    info_file = d / "info.json"
    if info_file.exists():
        info = json.loads(info_file.read_text(encoding="utf-8"))
    else:
        info = fetch.probe(job["url"])
        info_file.write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
    video = fetch.download(job["url"], d, job["start"], job["end"], info.get("duration"))
    dur = _duration(video)
    chat_file = None
    if info.get("extractor") == "Youtube" and info.get("was_live"):
        _step(job_id, "fetching_video", 15)
        chat_file = fetch.download_chat(job["url"], d)

    _step(job_id, "transcribing_audio", 20)
    wav = transcribe.extract_audio(video, d / "audio.wav")
    lang = None if job["lang"] in (None, "", "auto") else job["lang"]
    words, spoken = transcribe.transcribe(wav, d / "transcript.json", lang,
                                          progress=lambda f: _step(job_id, "transcribing_audio", 20 + 30 * f))
    cap_lang = job["cap_lang"] or spoken

    _step(job_id, "finding_highlights", 52)
    pcm = transcribe.read_pcm(wav)
    loud = signals.loudness_db(pcm)
    chat = fetch.chat_series(chat_file, job["start"], len(loud))
    sig = signals.build(mode, loud, words, info.get("_raw_heatmap"), job["start"], chat)
    title = info.get("title", "")
    cuts = [c["start"] - job["start"] for c in info.get("_chapters") or [] if 0 < c["start"] - job["start"] < dur]
    cands = find_moments(mode, sig, words, dur, n, min_len, max_len, cuts)
    if not cands:
        raise RuntimeError("Không tìm được khoảnh khắc nào đủ tốt trong đoạn này.")
    clips, warn = choose(mode, cands, n, title, cap_lang)
    good = [c for c in clips if c["score"] >= MIN_RENDER_SCORE]
    clips = good if len(good) >= 2 else sorted(clips, key=lambda c: -c["score"])[:2]   # weak clips are not rendered
    if opts.get("voiceover", True):
        warn = _voiceover(job_id, d, clips, words, cap_lang, title, mode, warn)

    (d / "clips").mkdir(exist_ok=True)
    db.execute("DELETE FROM clips WHERE job_id=?", (job_id,))
    auto.make_room()
    rows, plans = [], {}
    with ThreadPoolExecutor(2, thread_name_prefix="director") as pool:       # the AI thinks while the GPU works on earlier clips
        for i, c in enumerate(clips):
            row = dict(id=db.new_id("clip"), job_id=job_id, idx=i + 1, start=c["start"], end=c["end"], title=c.get("title", ""),
                       hook=c.get("hook", "") if opts.get("hook", True) else "", caption=c.get("caption", ""),
                       reason=c.get("reason", ""), topic=c.get("topic", ""), score=c["score"], signals=c["signals"],
                       transcript=c["text"], status="queued", tone=c.get("tone", ""), voiceover=c.get("voiceover", ""))
            db.insert("clips", **row)
            rows.append(row)
        for i, (row, c) in enumerate(zip(rows, clips)):
            _step(job_id, "directing", 66 + 8 * i / len(rows))
            project.cut_source(row, video, dur)
            project.facts(row)
            plans[row["id"]] = pool.submit(auto.draft, row, {**job, "title": title}, c.get("tone", ""), c.get("vo"))
        for i, row in enumerate(rows):
            _step(job_id, "finalizing", 74 + 26 * i / len(rows))
            try:
                edit, w = plans[row["id"]].result()
                edit, fixed, _ = auto.polish(row, edit)
                project.save(row, edit, "Bản dựng đầu tiên" + (f" ({', '.join(fixed).lower()})" if fixed else ""), "Đạo diễn")
                warn = " · ".join(dict.fromkeys(x for x in (warn, w) if x))
                auto.finish(row, lambda f: _step(job_id, "finalizing", 74 + 26 * (i + f) / len(rows)))
            except Cancelled:
                raise
            except Exception as e:  # noqa: BLE001 - one bad clip must not kill the job
                log.exception("render failed")
                db.update("clips", row["id"], status="failed", error=str(e)[-300:])
    video.unlink(missing_ok=True)          # disk is tight: each clip keeps its own footage, the 1-3 GB source goes
    return warn


def _source(job, d):
    """The job's source video; downloaded again if it was dropped after the job finished."""
    src = d / "source.mp4"
    if not src.exists():
        info = json.loads((d / "info.json").read_text(encoding="utf-8"))
        src = fetch.download(job["url"], d, job["start"], job["end"], info.get("duration"))
    return src


def rerender(clip_id):
    clip = db.get("clips", clip_id)
    job = db.get("jobs", clip["job_id"])
    if project.load(clip):                                     # made (or opened) in the studio
        try:
            auto.ensure_source(clip, job)
            auto.finish(clip, lambda f: db.update("clips", clip_id, progress=int(100 * f)))
        except Exception as e:  # noqa: BLE001
            log.exception("render failed")
            db.update("clips", clip_id, status="ready" if Path(clip["file"] or "/x").exists() else "failed", error=str(e)[-300:])
        return
    mode = job["mode"]
    d = job_dir(job["id"])
    words = json.loads((d / "transcript.json").read_text(encoding="utf-8"))
    opts = job["options"] or {}
    spoken = words["language"]
    cap_lang = job["cap_lang"] or spoken
    layout = pick_style("layout", clip.get("layout") or job["layout"], None, mode)
    caption = templates.get("caption", pick_style("caption", clip.get("caption_style") or opts.get("caption"), None, mode), mode)
    hook_tpl = templates.get("hook", pick_style("hook", clip.get("hook_style") or opts.get("hook_style"), None, mode), mode)
    size = caption["style"].get("words", 3)
    groups = render.caption_groups(words["words"], clip["start"], clip["end"], size=size)
    vo = None
    if (clip.get("voiceover") or "").strip():
        vo = d / "clips" / f"{clip['idx']:02d}.vo.wav"
        txt = vo.with_suffix(".txt")
        max_s = clip["end"] - clip["start"] - voice.DELAY - 0.6
        if not vo.exists() or not txt.exists() or txt.read_text(encoding="utf-8") != clip["voiceover"] \
                or _duration(vo) > max_s + 0.05:     # new text, or the clip got shorter
            vo.with_suffix(".words.json").unlink(missing_ok=True)
            try:
                voice.synth_many([{"text": clip["voiceover"], "out": vo, "max_s": max_s}], cap_lang if cap_lang in VOICES else "en")
                txt.write_text(clip["voiceover"], encoding="utf-8")
            except Exception as e:  # noqa: BLE001
                db.update("clips", clip_id, status="failed", error=f"Lồng tiếng lỗi: {str(e)[-200:]}")
                return
        groups = render.caption_groups(voice.words_of(vo, clip["start"], cap_lang if cap_lang in VOICES else "en"),
                                       clip["start"], clip["end"], size=size)
    tr = None
    if not vo and opts.get("captions", True) and cap_lang != spoken:
        try:
            tr = judge.translate({"0": [" ".join(w["w"] for w in g) for g in groups]}, cap_lang).get("0")
        except judge.LLMError:
            tr = None
    out = Path(clip["file"] or d / "clips" / f"{clip['idx']:02d}.mp4")
    db.update("clips", clip_id, status="rendering", error=None)
    try:
        used, _ = render.render(_source(job, d), out, clip["start"], clip["end"], words["words"],
                                templates.get("layout", layout, mode), caption, hook_tpl, hook=clip["hook"] or "",
                                translated=tr, captions=opts.get("captions", True), groups=groups, vo=vo, vo_delay=voice.DELAY)
        text = " ".join(w["w"] for w in words["words"] if clip["start"] <= w["s"] < clip["end"])
        if not db.query("SELECT id FROM clips WHERE job_id=? AND status='queued' AND id<>?", (job["id"], clip_id)):
            (d / "source.mp4").unlink(missing_ok=True)   # last queued re-render of this job: drop the re-fetched source
        db.update("clips", clip_id, status="ready", file=str(out), thumb=str(out.with_suffix(".jpg")), transcript=text,
                  layout=layout, layout_used=used, caption_style=caption["id"], hook_style=hook_tpl["id"])
    except Exception as e:  # noqa: BLE001
        log.exception("rerender failed")
        db.update("clips", clip_id, status="failed", error=str(e)[-300:])
