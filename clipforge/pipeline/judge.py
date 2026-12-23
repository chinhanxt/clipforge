"""Language-model steps, each one small enough for a weak model.

  rank      - pick the best candidate windows BY ID, give each a 0-100 score and a tone from a fixed list
  copy      - write title / hook / caption / reason / topic for a few picked clips
  translate - translate caption lines one-for-one

Timestamps, lengths, overlaps and template choice are all done in code; the model never does arithmetic.
Prompts (the "skills" the model reads) live in clipforge/prompts/*.md.
"""
import re

from ..llm import LLMError, run

TONES = ("hype", "funny", "shock", "drama", "story", "advice")

LANG_NAMES = {"vi": "Vietnamese", "en": "English", "es": "Spanish", "pt": "Portuguese", "de": "German",
              "fr": "French", "ru": "Russian", "ja": "Japanese", "ko": "Korean", "zh": "Chinese",
              "id": "Indonesian", "th": "Thai", "hi": "Hindi", "ar": "Arabic", "it": "Italian", "tr": "Turkish"}

VI = re.compile(r"[ăâđêôơưàảãạáằẳẵặắầẩẫậấèẻẽẹéềểễệếìỉĩịíòỏõọóồổỗộốờởỡợớùủũụúừửữựứỳỷỹỵý]", re.I)
EMOJI = re.compile(r"[\U0001F000-\U0001FAFF☀-➿]")

__all__ = ["LLMError", "TONES", "rank", "copy", "translate", "voiceover"]


def _mmss(t):
    return f"{int(t // 60)}:{int(t % 60):02d}"


def _int(v, lo=0, hi=100):
    try:
        return max(lo, min(hi, int(round(float(v)))))
    except (TypeError, ValueError):
        return None


# ---------- rank ----------
def rank(mode, cands, n, title, backend=None, stats=None):
    """cands: [{id, start, end, signals, text}] -> [{id, score, tone}] best first."""
    blocks = []
    for c in cands:
        sig = ", ".join(f"{k} {v}" for k, v in c["signals"].items()) or "none"
        blocks.append(f"#{c['id']}  [{_mmss(c['start'])}-{_mmss(c['end'])}, {round(c['end'] - c['start'])}s]  signals: {sig}\n{c['text']}")
    ids = {c["id"] for c in cands}

    def validate(obj):
        picks, seen = [], set()
        raw = obj.get("picks")
        if not isinstance(raw, list):
            return obj, ['The JSON must have a "picks" list.']
        for p in raw:
            if not isinstance(p, dict):
                continue
            pid, score = _int(p.get("id"), 0, 10**6), _int(p.get("score"))
            if pid not in ids or pid in seen or score is None:
                continue
            tone = str(p.get("tone", "")).strip().lower()
            seen.add(pid)
            picks.append({"id": pid, "score": score, "tone": tone if tone in TONES else ""})
        if not picks:
            return obj, [f'No valid pick. Use only ids from this list: {sorted(ids)}; "score" is a whole number 0-100.']
        return sorted(picks, key=lambda p: -p["score"])[:n], []

    return run(f"rank_{mode}", {"title": title, "n": str(n), "count": str(len(cands)), "tones": ", ".join(TONES),
                                "candidates": "\n\n".join(blocks)}, validate, backend, stats=stats)


# ---------- copy ----------
def copy(clips, cap_lang, title, backend=None, stats=None, batch=4):
    """clips: [{id, text, tone}] -> ({id: {title, hook, caption, reason, topic}}, [errors]).
    Batches of `batch` clips; a failed batch is skipped (its clips get the caller's fallback text)."""
    lang = LANG_NAMES.get(cap_lang, cap_lang)
    out, failed = {}, []
    for k in range(0, len(clips), batch):
        part = clips[k:k + batch]
        ids = [c["id"] for c in part]

        def validate(obj, ids=ids):
            errs, good = [], {}
            rows = {(_int(r.get("id"), 0, 10**6)): r for r in obj.get("clips", []) if isinstance(r, dict)}
            for i in ids:
                r = rows.get(i)
                if not r:
                    errs.append(f"Clip id {i} is missing.")
                    continue
                f = {key: str(r.get(key, "")).strip() for key in ("title", "hook", "caption", "reason", "topic")}
                e = []
                if not f["title"] or len(f["title"]) > 90:
                    e.append("title must be 1-90 characters")
                if f["hook"] and not 2 <= len(f["hook"].split()) <= 9:
                    e.append("hook must be 2-9 words")
                if EMOJI.search(f["hook"] + f["title"]):
                    e.append("no emoji in title or hook")
                if f["caption"].count("#") < 2:
                    e.append("caption must end with 2-5 hashtags")
                if not f["reason"] or not VI.search(f["reason"]):
                    e.append("reason must be written in Vietnamese with full diacritics")
                if cap_lang == "vi" and not VI.search(f["title"] + f["hook"]):
                    e.append("title and hook must be Vietnamese with full diacritics")
                if e:
                    errs.append(f"Clip id {i}: " + "; ".join(e) + ".")
                else:
                    good[i] = f
            return good, errs

        body = "\n\n".join(f"#{c['id']}  tone: {c.get('tone') or 'story'}\n{c['text']}" for c in part)
        try:
            got = run("copy", {"title": title, "lang": lang, "count": str(len(part)), "clips": body}, validate,
                      backend, stats=stats, partial=True)
            out.update(got)
            if len(got) < len(part):
                failed.append(f"{len(part) - len(got)} clip thiếu chữ")
        except LLMError as e:
            failed.append(str(e)[:200])
    return out, failed


# ---------- translate ----------
def translate(groups, target, backend=None, stats=None):
    """{clip_key: [caption phrases]} -> {clip_key: same number of phrases in `target`} in ONE call.
    A clip whose line count comes back wrong is left out (the caller keeps its original captions)."""
    groups = {str(k): v for k, v in groups.items() if v}
    if not groups:
        return {}

    def validate(obj):
        good, errs = {}, []
        for k, lines in groups.items():
            got = obj.get(k)
            if isinstance(got, list) and len(got) == len(lines):
                good[k] = [str(x).strip() for x in got]
            else:
                errs.append(f'Clip "{k}" must have exactly {len(lines)} lines, same order '
                            f"(you gave {len(got) if isinstance(got, list) else 0}).")
        return good, errs

    body = "\n\n".join(f'Clip "{k}" ({len(v)} lines):\n' + "\n".join(f"{i}. {t}" for i, t in enumerate(v, 1))
                       for k, v in groups.items())
    example_keys = ", ".join(f'"{k}": [...{len(v)} lines]' for k, v in groups.items())
    return run("translate", {"lang": LANG_NAMES.get(target, target), "clips": body, "shape": "{" + example_keys + "}"},
               validate, backend, stats=stats, partial=True)


# ---------- voiceover ----------
def voiceover(clips, lang, title, backend=None, stats=None):
    """clips: [{id, words (target count), info}] -> {id: narrator text}. Clips that fail validation are left out."""
    want = {c["id"]: c["words"] for c in clips}

    def validate(obj):
        good, errs = {}, []
        rows = {_int(r.get("id"), 0, 10**6): r for r in obj.get("clips", []) if isinstance(r, dict)}
        for i, n in want.items():
            text = " ".join(str((rows.get(i) or {}).get("voiceover", "")).split()).strip('"')
            k = len(text.split())
            e = []
            if not text:
                e.append("missing")
            elif not 0.6 * n <= k <= 1.2 * n:
                e.append(f"has {k} words, needs about {n}")
            if "#" in text or EMOJI.search(text):
                e.append("no hashtags or emoji")
            if lang == "en" and VI.search(text):
                e.append("must be English")
            if e:
                errs.append(f"Clip id {i}: " + "; ".join(e) + ".")
            else:
                good[i] = text
        return good, errs

    body = "\n\n".join(f"#{c['id']}  about {c['words']} words\n{c['info']}" for c in clips)
    return run("voiceover", {"title": title, "lang": LANG_NAMES.get(lang, lang), "count": str(len(clips)), "clips": body},
               validate, backend, stats=stats, partial=True)
