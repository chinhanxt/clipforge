"""The director: one small AI call per clip that picks templates and fills them in. Everything it says is checked;
what does not pass is dropped, and without any AI the clip still gets its style, headline, captions and rhythm."""
import re

from .. import llm
from . import bank

LANG = {"vi": "Vietnamese", "en": "English", "es": "Spanish", "pt": "Portuguese", "fr": "French", "de": "German", "id": "Indonesian", "ja": "Japanese", "ko": "Korean", "zh": "Chinese", "hi": "Hindi"}
UNITS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = {w: (i + 2) * 10 for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())}
SMALL = {"một": 1, "hai": 2, "ba": 3, "bốn": 4, "năm": 5, "sáu": 6, "bảy": 7, "tám": 8, "chín": 9, "mười": 10, "first": 1, "second": 2, "third": 3, "once": 1, "twice": 2, "half": 50, "double": 2, "hundred": 100, "thousand": 1000, "million": 1000000, "billion": 1000000000, "k": 1000, "m": 1000000}
ENERGY = {"hype": 3, "shock": 3, "funny": 2, "drama": 1, "story": 1, "advice": 1}


def _numbers(text):
    """Every number a text mentions, in digits or words: {"6", "25", "44000"}."""
    low = text.lower().replace(",", "").replace("\u202f", "")
    out = {d.rstrip(".").lstrip("0") or "0" for d in re.findall(r"\d+(?:\.\d+)?", low)}
    run = None
    for w in re.findall(r"[^\W\d_]+|\d+(?:\.\d+)?", low):
        n = UNITS.index(w) if w in UNITS else TENS.get(w, SMALL.get(w))
        if n is None:
            run = float(w) if re.fullmatch(r"\d+(?:\.\d+)?", w) else None
            continue
        out.add(str(n))
        if run is not None:
            run = run * n if n >= 100 else run + n
            out.add(f"{run:.10g}")
            if run >= 1000:
                out |= {f"{run / 1000:.10g}", f"{run / 1e6:.10g}"}
        else:
            run = float(n)
    return out


def _texts(b, props):
    """Everything a template would show as text; how far a camera moves is not a claim."""
    show = b["kind"] == "graphic"
    for k, v in props.items():
        if not show and b["props"][k]["type"] == "number" and k in MOVES:
            continue
        if isinstance(v, str):
            yield v
        elif isinstance(v, (int, float)):
            yield f"{v:.10g}"
        elif isinstance(v, list):
            for x in v:
                yield from [str(y) for y in x.values()] if isinstance(x, dict) else [str(x)]


def schema(b):
    def one(k, p):
        t = p["type"]
        need = "!" if p.get("need") else ""
        if t in ("text", "rich"):
            return f'{k}{need}: text max {p["max"]}' + (" (*stars* on key words)" if t == "rich" else "")
        if t == "choice":
            return f'{k}{need}: one of {"/".join(p["of"])}'
        if t == "list":
            return f'{k}{need}: {p["min"]}-{p["max"]} texts, each max {p["each"]}'
        if t == "rows":
            return f'{k}{need}: {p["min"]}-{p["max"]} rows of {{{", ".join(one(a, q) for a, q in p["of"].items())}}}'
        if t == "number":
            return f'{k}{need}: number {p.get("min", "")}-{p.get("max", "")}'
        return f"{k}{need}: {t}"
    return "; ".join(one(k, p) for k, p in (b.get("props") or {}).items() if p["type"] != "color") or "none"


MOVES = {"count", "zoom", "at"}      # numbers that steer a move, not facts
NOT_FOR_AI = {"moody", "swipe", "dot-reveal", "rabbit-hole", "pastel-word", "cover-star", "profile-wall", "place-in-grid", "headline-wall", "reel-frame", "timeline-look", "check-pills", "phone-fan", "broll-split", "wave-trim", "uninstall",
              "tap", "comment-box", "headline-box", "noise", "orbit", "carousel-spin", "fan-build", "glass-widgets", "select-resize", "lean-in"}   # need the owner's own material or taste: by hand or on request


def menu(style, person, all_effects=False):
    """Templates the director sees for a style: its own graphics, plus effects when a speaker can be cut out."""
    b = bank.blocks()
    ids = list(style["graphics"])
    if person:
        ids += [i for i, x in b.items() if x["kind"] == "effect" and (all_effects or i not in NOT_FOR_AI)]
    else:
        ids += [i for i in ("reject-stamp", "tier-list", "messages") if i in b]
    return [b[i] for i in dict.fromkeys(ids)]


def pick_styles(tone, talky, gaming, fixed=None, n=4):
    """Styles that suit the measured clip, best first."""
    if fixed and fixed in bank.styles():
        return [bank.style(fixed)]
    want = set(["gaming", "stream"] if gaming else ["podcast", "talk", "story", "business"] if talky else ["action", "sport", "comedy", "any"])
    def score(s):
        return 3 * (tone in s["tones"]) + len(want & set(s["for"])) + ("any" in s["for"])
    return sorted(bank.styles().values(), key=lambda s: -score(s))[:n]


def direct(clip, words, title, lang, styles, person, dur, backend=None, stats=None, everything=False):
    """clip: {title, hook, topic, text, tone}; words: transcript words of the clip with their index "i". -> checked plan."""
    first = styles[0]
    blocks = {}
    for s in styles:
        blocks.update({b["id"]: b for b in menu(s, person, everything)})
    idx = {w["i"]: w for w in words}
    said = " ".join(w["w"] for w in words)
    known = _numbers(said) | _numbers(title + " " + clip.get("title", ""))
    most = max(1, min(6, round(dur / 7)))
    start = words[0]["s"] if words else 0

    def validate(o):
        errs, out = [], {"style": o.get("style") if o.get("style") in {s["id"] for s in styles} else first["id"]}
        hook = bank.clean_text(o.get("hook"), 80)
        if not hook or not 2 <= len(hook.replace("*", "").split()) <= 11:
            errs.append('"hook" must be 3-8 words')
        elif _numbers(hook) - known:
            errs.append(f'"hook" has a number nobody says: {", ".join(_numbers(hook) - known)}')
        else:
            out["hook"] = hook
        out["alt"] = [t for t in (bank.clean_text(x, 80) for x in o.get("alt") or [] if isinstance(x, str)) if t and not _numbers(t) - known][:2]
        out["tag"] = bank.clean_text(o.get("tag"), 18) or ""
        out["keys"] = [str(k)[:30] for k in o.get("keys") or [] if isinstance(k, str)][:8]
        out["fix"] = {str(k): str(v)[:30] for k, v in (o.get("fix") or {}).items() if str(k).isdigit() and int(k) in idx} if isinstance(o.get("fix"), dict) else {}
        cut, gone = [], 0.0
        for c in o.get("cut") or []:
            if isinstance(c, list) and len(c) == 2 and all(isinstance(x, int) and x in idx for x in c) and c[0] <= c[1]:
                d = idx[c[1]]["e"] - idx[c[0]]["s"]
                if gone + d <= .35 * dur:
                    cut.append(c)
                    gone += d
        out["cut"] = cut
        good, seen, last, cam = [], set(), -9.0, 0
        for n, g in enumerate(o.get("graphics") or [], 1):
            if not isinstance(g, dict):
                continue
            b = blocks.get(g.get("block"))
            where = f"graphics {n} ({g.get('block')})"
            if not b:
                errs.append(f"{where}: not in the template list")
                continue
            if g.get("word") not in idx:
                errs.append(f"{where}: \"word\" must be a word number from the transcript")
                continue
            props, bad = bank.check_props(b, g.get("props") if isinstance(g.get("props"), dict) else {})
            made_up = {x for t in _texts(b, props) for x in _numbers(t)} - known if b["id"] not in ("list", "lineup", "countdown-flip", "tier-list", "todo", "checklist") else set()
            if b["id"] == "pointer":
                made_up = set()
            if made_up:
                bad.append(f"number {', '.join(sorted(made_up))} is never said")
            if bad:
                errs += [f"{where}: {x}" for x in bad]
                continue
            t, (lo, hi) = idx[g["word"]]["s"], b.get("secs") or [1.5, 4]
            try:
                d = min(hi, max(lo, float(g.get("secs") or lo)))
            except (TypeError, ValueError):
                d = lo
            if any(idx[a]["s"] <= t <= idx[z]["e"] for a, z in cut) or b["id"] in seen or t < last + .25 or len(good) >= most:
                continue
            if b.get("group") == "camera":
                cam += 1
                if cam > 1:
                    continue
            good.append({"block": b["id"], "t": round(max(start, t - .08), 2), "dur": round(d, 2), "props": props})
            seen.add(b["id"])
            last = t + d
        out["graphics"] = good
        e = o.get("end")
        if isinstance(e, dict) and e.get("text"):
            p, bad = bank.check_props(bank.blocks()["end-ask"], e)
            if not bad:
                out["end"] = p
        return out, errs

    lines, line = [], []
    for w in words:
        line.append(f"{w['i']}:{w['w']}")
        if w["w"][-1:] in ".?!" or len(line) >= 14:
            lines.append(f"[{line_time(idx, line) - start:.1f}s] " + " ".join(line))
            line = []
    if line:
        lines.append(f"[{line_time(idx, line) - start:.1f}s] " + " ".join(line))
    picture = "one speaker fills the frame; templates marked (behind) appear behind their head" if person else "game or screen footage"
    return llm.run("direct", {
        "title": title, "about": f"{clip.get('title', '')}. {clip.get('topic', '')}", "dur": f"{dur:.0f}", "lang": LANG.get(lang, lang), "picture": picture,
        "words": "\n".join(lines) or "(nobody speaks: use word-free choices, graphics [])", "styles": "\n".join(f"- {s['id']}: {s['what']}" for s in styles),
        "blocks": "\n".join(f"- {b['id']}{' (behind)' if 'back' in b.get('layers', ()) else ''}: {b['what']} | {b.get('when', '')} | {'-'.join(str(x) for x in b.get('secs', []))} s | {schema(b)}" for b in blocks.values()),
        "max": str(most), "hook_secs": str(first["hook"]["secs"])}, validate, backend, timeout=240, stats=stats, partial=True)


def line_time(idx, line):
    return idx[int(line[0].split(":", 1)[0])]["s"]


def tighten(words, s, e, cut=(), pause=.62, breath=.2):
    """Pieces of [s, e] to keep: chosen cuts out, long silences between words shortened to a breath."""
    ws = [w for w in words if s - .05 <= w["s"] and w["e"] <= e + .3]
    by = {w["i"]: w for w in ws}
    drop = [(by[a]["s"] - .04, by[b]["e"] + .06) for a, b in cut if a in by and b in by]
    if pause:
        for a, b in zip(ws, ws[1:]):
            if b["s"] - a["e"] > pause:
                drop.append((a["e"] + breath, b["s"] - breath * .6))
    out, at = [], s
    for a, b in sorted(drop):
        a, b = max(a, at), min(b, e)
        if b - a < .12:
            continue
        if a - at > .25:
            out.append([round(at, 2), round(a, 2)])
        at = b
    if e - at > .25:
        out.append([round(at, 2), round(e, 2)])
    return out or [[s, e]]
