"""What the studio, the chat and MCP clients do to a clip: open, describe, change, look, check, render."""
import json
import logging
import threading
from pathlib import Path

import cv2
import numpy as np

from . import db, worker
from .config import JOBS
from .edit import auto, bank, compile as comp_, direct, export, picture, project, qc

log = logging.getLogger("clipforge.studio")
_opening, _prep = {}, {}
listeners = set()                                              # callables(event dict); the web socket subscribes


def tell(**event):
    for f in list(listeners):
        try:
            f(event)
        except Exception:  # noqa: BLE001
            listeners.discard(f)


class Problem(ValueError):
    """A request that cannot be done, said in plain words."""


def clip_job(cid):
    clip = db.get("clips", cid)
    if not clip:
        raise Problem(f"Không có clip {cid}")
    return clip, db.get("jobs", clip["job_id"])


def url_of(p):
    p = Path(p)
    return f"/media/{p.relative_to(JOBS)}?v={int(p.stat().st_mtime)}" if p.exists() else None


# ---------- open ----------
def is_open(clip):
    return bool(project.load(clip)) and (project.folder(clip) / "src.mp4").exists()


def open_clip(cid, wait=False):
    """Footage and edit.json on disk; downloads the source again if it was dropped. Runs in the background."""
    clip, job = clip_job(cid)
    if is_open(clip):
        return "ready"
    if job["status"] == "running" or clip["status"] in ("queued", "rendering"):
        raise Problem("Clip đang được dựng, chờ xong rồi mở")

    def go():
        try:
            auto.make_room()
            auto.upgrade(clip, job)
            _opening[cid] = {"state": "ready"}
        except Exception as e:  # noqa: BLE001
            log.exception("open failed")
            _opening[cid] = {"state": "error", "error": str(e)[-240:]}
        tell(type="open", clip=cid, **_opening[cid])
    if _opening.get(cid, {}).get("state") != "opening":
        _opening[cid] = {"state": "opening"}
        t = threading.Thread(target=go, daemon=True)
        t.start()
        if wait:
            t.join(900)
    return _opening[cid]["state"]


def _ready(cid):
    clip, job = clip_job(cid)
    if not is_open(clip):
        s = open_clip(cid, wait=True)
        if s != "ready":
            raise Problem(_opening[cid].get("error") or "Không mở được clip")
        clip = db.get("clips", cid)
    return clip, job


# ---------- compile and preview files ----------
def public(comp, clip):
    c = {**comp, "media": [url_of(m) for m in comp["media"]]}
    s = c["sound"]
    if s.get("vo"):
        c["sound"] = {**s, "vo": {**s["vo"], "url": url_of(s["vo"]["file"])}}
    return c


def prepare(clip, comp):
    """The preview proxy, and the cut-out if this edit puts something behind the speaker. Background when slow."""
    cid, d = clip["id"], project.folder(clip)
    need = project.matte_spans(comp)
    have = (project._json(d / "matte.json") or {})
    spans = have.get("spans", have) if isinstance(have, dict) else have
    covered = all(any(x <= a + .05 and y >= b - .05 for x, y in spans or []) for a, b in need)
    note = project._json(d / "proxy.json")
    if covered and note and (d / "proxy.mp4").exists() and (note["kind"] == "stack") >= bool(need) and note.get("matte") == project._json(d / "matte.json"):
        return {"state": "ready", "url": url_of(d / "proxy.mp4"), "stack": note["kind"] == "stack"}

    def go():
        while True:
            _prep[cid]["again"] = False
            try:
                project.ready_matte(clip, project.build(clip))
                key = project.proxy(clip)
                ev = {"state": "ready", "url": url_of(d / "proxy.mp4"), "stack": key["kind"] == "stack"}
            except Exception as e:  # noqa: BLE001
                log.exception("proxy failed")
                ev = {"state": "error", "error": str(e)[-200:]}
            if not _prep[cid]["again"]:
                break
        _prep.pop(cid, None)
        tell(type="proxy", clip=cid, **ev)
    if cid in _prep:
        _prep[cid]["again"] = True
    else:
        _prep[cid] = {"again": False}
        threading.Thread(target=go, daemon=True).start()
    return {"state": "working", "url": url_of(d / "proxy.mp4"), "stack": bool(note and note["kind"] == "stack")}


def view(cid):
    """Everything the studio needs in one go."""
    clip, job = clip_job(cid)
    if not is_open(clip):
        return {"open": False, "state": _opening.get(cid, {}).get("state", "closed"), "error": _opening.get(cid, {}).get("error")}
    edit = project.load(clip)
    comp = project.build(clip, edit)
    src = project._json(project.folder(clip) / "src.json")
    a, b = src["offset"], src["offset"] + src["dur"]
    f = project.facts(clip)
    return {"open": True, "edit": edit, "comp": public(comp, clip), "proxy": prepare(clip, comp), "src": src, "versions": project.versions(clip),
            "words": [w for w in project.words(clip) if a <= w["s"] < b], "cam": bool(f["cam"]), "duo": bool(f["duo"]), "job": job["title"]}


def commit(cid, edit, note, by):
    clip, _ = _ready(cid)
    bad = project.check(edit, clip)
    if bad:
        raise Problem("; ".join(bad))
    comp = project.build(clip, edit)
    edit = project.save(clip, edit, note, by)
    proxy = prepare(clip, comp)
    tell(type="clip", clip=cid, rev=edit["rev"], by=by, note=note)
    return {"edit": edit, "comp": public(comp, clip), "proxy": proxy, "versions": project.versions(clip)}


def render(cid):
    clip, _ = _ready(cid)
    worker.queue_rerender(cid)
    tell(type="render", clip=cid)
    return "Đã xếp hàng xuất video"


# ---------- operations: small changes in the words of someone looking at the clip ----------
OPS = """Each op is an object with "do":
{"do":"style","id"}  {"do":"layout","id": fit|tall|fill|face|cam|duo}
{"do":"hook","text"?,"tag"?,"block"?,"secs"?,"keep"?}  (*stars* around key words; text "" removes it; keep true = whole clip)
{"do":"captions","on"?: "auto"|true|false,"block"?,"words"?: 1-8,"size"?: 0.6-1.5,"y"?: 0 top - 1 bottom,"keys"?: [words to light up]}
{"do":"spell","word": n,"text"}  (fix one caption word, "" hides it)
{"do":"add","block","word": n or "t": seconds in the clip,"secs"?,"props"}
{"do":"change","id","word"?|"t"?,"secs"?,"props"? (merged),"block"?}   {"do":"remove","id"}
{"do":"cut","from": word n,"to": word n} or {"do":"cut","t": [a, b] in clip seconds}
{"do":"keep","from": word n,"to": word n}  (bring words back)
{"do":"trim","from"?: word n,"to"?: word n}  (new first / last word; may reach outside the clip into nearby speech)
{"do":"tighten","pause"?: 0.62}  (remove silences)   {"do":"uncut"}  (bring back everything between first and last word)
{"do":"end","text","cta"?} or {"do":"end","text": ""}   {"do":"transition","block": id or ""}
{"do":"sfx","on": bool}   {"do":"color","accent": "#RRGGBB"}   {"do":"progress","on": bool}   {"do":"handle","text"}"""


def apply(edit, ops, words):
    """-> new edit. Raises Problem at the first op that makes no sense, so nothing is half done."""
    e = json.loads(json.dumps(edit))
    by = {w["i"]: w for w in words}

    def word(n, name="word"):
        try:
            return by[int(n)]
        except (KeyError, TypeError, ValueError):
            raise Problem(f'"{name}": không có từ số {n}') from None

    def when(op, default=None):
        if op.get("word") is not None:
            return round(word(op["word"])["s"] - .08, 2)
        if op.get("t") is not None:
            return round(comp_.Timeline(e["keep"]).source(float(op["t"])), 2)
        return default
    for op in ops:
        do = op.get("do")
        if do == "style":
            e["style"] = op["id"]
        elif do == "layout":
            e["layout"] = op["id"]
        elif do == "hook":
            h = e.setdefault("hook", {})
            h.update({k: op[k] for k in ("text", "tag", "block", "secs", "keep") if k in op})
        elif do == "captions":
            c = e.setdefault("captions", {})
            c.update({k: op[k] for k in ("on", "block", "words", "size", "y", "keys") if k in op})
        elif do == "spell":
            word(op.get("word"))
            e.setdefault("captions", {}).setdefault("fix", {})[str(int(op["word"]))] = str(op.get("text", ""))
        elif do == "add":
            at = when(op)
            b = bank.blocks().get(op.get("block"))
            if at is None:
                raise Problem('"add" cần "word" hoặc "t"')
            if not b:
                raise Problem(f"Không có mẫu {op.get('block')}")
            e.setdefault("graphics", []).append({"block": op["block"], "t": at, "dur": float(op.get("secs") or b.get("secs", [2.5])[0]), "props": op.get("props") or {}})
        elif do in ("change", "remove"):
            g = next((g for g in e.get("graphics", []) if g["id"] == op.get("id")), None)
            if not g:
                raise Problem(f"Không có đồ hoạ {op.get('id')}")
            if do == "remove":
                e["graphics"].remove(g)
            else:
                g["t"] = when(op, g["t"])
                g["dur"] = float(op.get("secs") or g["dur"])
                if op.get("block") and op["block"] != g["block"]:
                    g["block"], g["props"] = op["block"], op.get("props") or g["props"]
                else:
                    g["props"] = {**g["props"], **(op.get("props") or {})}
        elif do == "cut":
            tl = comp_.Timeline(e["keep"])
            a, b = (word(op.get("from"), "from")["s"] - .04, word(op.get("to"), "to")["e"] + .06) if "from" in op else (tl.source(float(op["t"][0])), tl.source(float(op["t"][1])))
            e["keep"] = [[round(x, 2), round(y, 2)] for k in e["keep"] for x, y in comp_.subtract(tuple(k), [(a, b)], .12)]
        elif do == "keep":                                     # bring words back, also from outside the clip
            a, b = word(op.get("from"), "from")["s"] - .06, word(op.get("to"), "to")["e"] + .1
            merged = []
            for x, y in sorted([*e["keep"], [round(a, 2), round(b, 2)]]):
                if merged and x <= merged[-1][1] + .05:
                    merged[-1][1] = max(merged[-1][1], y)
                else:
                    merged.append([x, y])
            e["keep"] = merged
        elif do == "trim":
            a = word(op["from"], "from")["s"] - .06 if op.get("from") is not None else e["keep"][0][0]
            b = word(op["to"], "to")["e"] + .12 if op.get("to") is not None else e["keep"][-1][1]
            keep = [[max(a, x), min(b, y)] for x, y in e["keep"] if min(b, y) - max(a, x) > .12] or [[a, b]]
            keep[0][0], keep[-1][1] = round(a, 2), round(b, 2)
            e["keep"] = keep
        elif do == "tighten":
            e["keep"] = [q for a, b in e["keep"] for q in direct.tighten(words, a, b, (), float(op.get("pause", .62)))]
        elif do == "uncut":
            e["keep"] = [[e["keep"][0][0], e["keep"][-1][1]]]
        elif do == "end":
            e["end"] = {k: op[k] for k in ("text", "cta") if op.get(k)} if op.get("text") else None
        elif do == "transition":
            e["transition"] = op.get("block") or ""
        elif do == "sfx":
            e["sfx"] = {"on": bool(op.get("on"))}
        elif do == "color":
            e.setdefault("tokens", {})["accent"] = op["accent"]
        elif do == "progress":
            e["progress"] = bool(op.get("on"))
        elif do == "handle":
            e["handle"] = str(op.get("text", ""))[:30]
        else:
            raise Problem(f'Không hiểu thao tác "{do}"')
    return e


def change(cid, ops, note="", by="Claude"):
    clip, _ = _ready(cid)
    try:
        e = apply(project.load(clip), ops, project.words(clip))
    except (KeyError, TypeError, ValueError) as x:
        raise x if isinstance(x, Problem) else Problem(f"Thao tác thiếu hoặc sai dữ liệu: {x}") from x
    return commit(cid, e, note, by)


def describe(cid, full=True):
    """The clip as text a model can work from: its lines with word numbers and what is on screen when."""
    clip, job = _ready(cid)
    e = project.load(clip)
    comp, words = project.build(clip, e), project.words(clip)
    tl = comp_.Timeline(e["keep"])
    out = [f"clip {cid}: {clip['title']} ({comp['dur']:.1f}s, score {clip['score']}, version {e.get('rev')}, from \"{job['title']}\")",
           f"style {e['style']}, layout {comp['picture']['layout']}, captions {e['captions'].get('on')}" + (f" ({e['captions']['block']})" if e["captions"].get("block") else ""),
           f"hook: {e['hook'].get('text') or '(none)'}" + (f" | other ideas: {' / '.join(e.get('alt') or [])}" if e.get("alt") else "")]
    if e.get("end"):
        out.append(f"end card: {e['end']['text']}")
    out.append("graphics:")
    for g in e.get("graphics", []):
        i = next((i for i in comp["items"] + comp["back"] if i["id"].split("-back")[0] == g["id"]), None)
        out.append(f"  {g['id']} {g['block']} " + (f"{i['at']:.1f}-{i['at'] + i['dur']:.1f}s" if i else "(not shown: its moment is cut or there is no room)") + f" {json.dumps(g['props'], ensure_ascii=False)}")
    if full:
        src = project._json(project.folder(clip) / "src.json")
        out.append("words (number:word, ~ = cut out or outside the clip):")
        line, first, near = [], None, [w for w in words if src["offset"] <= w["s"] < src["offset"] + src["dur"]]
        for w in near:
            on = tl.has((w["s"] + w["e"]) / 2)
            first = w if not line else first
            line.append(f"{'' if on else '~'}{w['i']}:{w['w']}")
            if w["w"][-1:] in ".?!" or len(line) >= 14:
                out.append(f"  [{tl.clip(first['s']):.1f}s] " + " ".join(line))
                line = []
        if line:
            out.append("  " + " ".join(line))
    return "\n".join(out)


def look(cid, times=None, width=300):
    """Real frames at clip times, side by side, as JPEG bytes."""
    clip, _ = _ready(cid)
    comp = project.build(clip)
    if not times:
        marks = [i["at"] + min(1.0, i["dur"] / 2) for i in comp["items"] if i["id"].startswith(("g", "hook", "end"))]
        times = sorted({round(t, 1) for t in marks})[:6] or [comp["dur"] * f for f in (.1, .5, .9)]
    times = [min(max(0, float(t)), comp["dur"] - .05) for t in times[:8]]
    m = project.ready_matte(clip, comp)
    ims = export.stills(comp, project.folder(clip) / "src.mp4", times, m)
    tiles = []
    for t, im in zip(times, ims):
        im = cv2.resize(im, (width, width * 16 // 9), interpolation=cv2.INTER_AREA)
        cv2.putText(im, f"{t:.1f}s", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 4, cv2.LINE_AA)
        cv2.putText(im, f"{t:.1f}s", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 255, 255), 1, cv2.LINE_AA)
        tiles.append(im)
    ok, j = cv2.imencode(".jpg", cv2.cvtColor(np.hstack(tiles), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 84])
    return j.tobytes()


def review(cid):
    clip, _ = _ready(cid)
    e = project.load(clip)
    found = qc.speech_checks(e, project.words(clip)) + qc.layout_checks(project.build(clip, e), project.facts(clip))
    out = project.folder(clip).parent / f"{clip['idx']:02d}.mp4"
    if out.exists() and clip.get("rendered") == e.get("rev"):
        found += qc.file_checks(out, clip.get("secs") or 0)
    return found


def redirect(cid, wish="", style=None, full=False, by="Đạo diễn"):
    """A new first cut by the director, with a wish in plain words."""
    clip, job = _ready(cid)
    old = project.load(clip)
    c = {**clip, "topic": f"{clip.get('topic') or ''}. The owner asks: {wish}" if wish else clip.get("topic"), "start": old["keep"][0][0], "end": old["keep"][-1][1]}
    edit, warn = auto.draft(c, {**job, "options": {**(job.get("options") or {}), "style": style or (job.get("options") or {}).get("style"), "full": full}}, clip.get("tone") or "", (old.get("vo") or {}).get("file"))
    edit, *_ = auto.polish(clip, edit)
    r = commit(cid, edit, f"Dựng lại: {wish}" if wish else "Dựng lại", by)
    return {**r, "warning": warn}


def catalog():
    """Styles and blocks for the library page and the inspector."""
    pub = {k: {"id": k, **{x: b.get(x) for x in ("kind", "group", "name", "what", "when", "secs", "props", "demo", "person", "cover", "layers", "scene", "sfx", "zone", "height", "words")}} for k, b in bank.blocks().items()}
    return {"styles": list(bank.styles().values()), "blocks": pub, "layouts": [{"id": k, "name": v["name"]} for k, v in picture.LAYOUTS.items()]}


# ---------- live demos: the same compiler over a neutral picture, never over the owner's footage ----------
_STILL = {"person": {"w": 960, "h": 540, "face": [.5042, .3261, .2759]}, "game": {"w": 960, "h": 540, "face": None}}
_SAY = "nobody expected this to work but the numbers doubled in one week and now everyone asks how".split()


def demo(kind, name, props=None):
    """comp of a looping sample: kind "block" or "style"."""
    b, dur = bank.blocks(), 6.0
    ws = [{"w": w, "s": round(.25 + i * .33, 2), "e": round(.25 + i * .33 + .3, 2), "i": i} for i, w in enumerate(_SAY)]
    e = {"src": {"offset": 0}, "keep": [[0, dur]], "style": "talk", "layout": "face", "hook": {}, "captions": {"on": False}, "graphics": [], "sfx": {"on": False}, "progress": False}
    still = "person"
    if kind == "style":
        s = bank.styles()[name]
        talk = "talk" in s["for"] or "podcast" in s["for"]
        still = "person" if talk else "game"
        e.update(style=name, layout="face" if talk else "fit", captions={"on": True, "keys": ["doubled", "nobody", "everyone"]}, progress=s.get("progress"), hook={"text": b[s["hook"]["block"]]["demo"]["text"], "secs": 2.7, "keep": False},
                 graphics=[{"id": "g", "block": s["graphics"][0], "t": 3.0, "dur": 2.7, "props": b[s["graphics"][0]]["demo"]}])
    else:
        x = b[name]
        if x["kind"] in ("effect", "graphic"):
            dur = min(5.0, max(2.4, (x.get("secs") or [2.5])[-1] * .8)) + .5
            e.update(keep=[[0, dur]], graphics=[{"id": "g", "block": name, "t": .12, "dur": dur - .3, "props": props or x.get("demo") or {}}], layout="face" if x["kind"] == "effect" else "fit")
            still = "person" if x["kind"] == "effect" else "game"
            e["style"] = "aurora" if x["kind"] == "graphic" else "talk"
        elif x["kind"] == "hook":
            own = next((s["id"] for s in bank.styles().values() if s["hook"]["block"] == name), "card")
            e.update(keep=[[0, 3.2]], style=own, hook={"text": (props or x["demo"])["text"], "block": name, "secs": 3.1, "keep": False, **{k: v for k, v in x["demo"].items() if k in ("tag", "sub")}}, layout="fit")
            still = "game"
        elif x["kind"] == "caption":
            own = next((s["id"] for s in bank.styles().values() if s["captions"]["block"] == name), "card")
            e.update(style=own, captions={"on": True, "block": name, "keys": ["doubled", "nobody", "everyone"]})
        elif x["kind"] == "transition":
            e.update(keep=[[0, 1.4], [4, 5.4]], transition=name, layout="fill")
            still = "game"
        elif x["kind"] in ("frame",):
            own = next((s["id"] for s in bank.styles().values() if s.get("frame") == name), "card")
            e.update(keep=[[0, 3]], style=own, layout="fit")
            still = "game"
        else:
            e.update(keep=[[0, 12]], end={"text": "Would you try it?", "cta": "Comment"}, style="aurora")
    st = _STILL[still]
    f = {"w": st["w"], "h": st["h"], "dur": 99, "scan": [{"t": t, "cut": t == 0, "faces": [st["face"]] if st["face"] else []} for t in range(0, 14)], "cam": None, "duo": None,
         "text": {"captions": None, "static": [], "busy": 0}, "face_share": 1 if st["face"] else 0, "big_face": .27, "duo_share": 0}
    media = [f"/scenes/{n}.webp" for n in ("podcast1", "game", "stream", "sports", "podcast2", "game", "stream", "sports")]
    comp = comp_.build(e, f, ws, media)
    return {**comp, "still": "/scenes/person.webp" if still == "person" else "/scenes/game.webp", "stack": still == "person", "poster": 4.6 if kind == "style" else comp["dur"] * .6}
