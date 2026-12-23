"""edit.json (what a person or a model writes) -> comp.json (what is drawn). Pure and deterministic, a few milliseconds.

edit.json keeps every time in seconds of the job's source, so captions and graphics stay on their words when a cut moves.
comp.json has clip seconds, pixel rectangles, final tokens, picture panes, scene effects and sound cues.
"""
import bisect
import re

from . import bank, picture, scene
from .picture import H, LOW, TOP, W

FPS = 30
SLURS = re.compile(r"\b(nigg\w*|n[i1]gg?a\w*|f[a@]gg?(?:ot)?\w{0,3}|retard\w*|tranny\w*|chink\w*|spic|kike\w*)\b", re.I)


def mask(word):
    return SLURS.sub(lambda m: m.group(0)[0] + "*" * (len(m.group(0)) - 1), word)


class Timeline:
    """Source seconds <-> clip seconds through the kept pieces."""

    def __init__(self, keep):
        self.segs, t = [], 0.0
        for a, b in keep:
            if b - a > .05:
                self.segs.append((a, b, t))
                t += b - a
        self.dur = round(t, 3)

    def clip(self, s):
        """Clip time of a source moment; a moment that was cut out lands on the next kept frame."""
        for a, b, t in self.segs:
            if s < a:
                return t
            if s < b:
                return t + s - a
        return self.dur

    def has(self, s):
        return any(a - .02 <= s < b for a, b, _ in self.segs)

    def source(self, c):
        i = max(0, bisect.bisect_right([t for *_, t in self.segs], c) - 1)
        a, b, t = self.segs[i]
        return min(b, a + c - t)


def spoken(words, tl, fix=None):
    """Kept words in clip time: [{w, at, end, i}]. fix = {"word index": "text"} ("" hides the word)."""
    out, fix = [], fix or {}
    for i, w in enumerate(words):
        mid = (w["s"] + w["e"]) / 2
        if not tl.has(mid):
            continue
        text = mask(str(fix.get(str(i), w["w"])).strip())
        if text:
            out.append({"w": text, "at": tl.clip(w["s"]), "end": max(tl.clip(w["s"]) + .08, tl.clip(w["e"])), "i": i})
    return out


def retimed(lines, tl):
    """Translated or rewritten captions: words of each line spread over the time of the line."""
    out = []
    for ln in lines or []:
        ws = str(ln.get("text", "")).split()
        a, b = tl.clip(ln["s"]), tl.clip(ln["e"])
        if not ws or b - a < .15:
            continue
        size = [len(w) + 2 for w in ws]
        t = a
        for w, n in zip(ws, size):
            d = (b - a) * n / sum(size)
            out.append({"w": mask(w), "at": t, "end": t + d, "i": None})
            t += d
    return out


def key_words(words, extra=()):
    """The words a style may light up: numbers, chosen keywords, and the longest word of a phrase if it is long."""
    want = {re.sub(r"\W", "", k).lower() for k in extra if k}
    for g in words:
        found = False
        for w in g:
            bare = re.sub(r"\W", "", w["w"]).lower()
            w["k"] = bool(re.search(r"\d", w["w"]) or bare in want)
            found |= w["k"]
        if not found and not want:
            top = max(g, key=lambda w: len(w["w"]))
            top["k"] = len(re.sub(r"\W", "", top["w"])) >= 6
    return words


def groups(words, size, chars=26):
    out, cur = [], []
    for w in words:
        if cur and (len(cur) >= size or w["at"] - cur[-1]["end"] > .55 or cur[-1]["w"][-1:] in ".?!…" or
                    (cur[-1]["w"][-1:] in ",;:" and len(cur) > 1) or sum(len(x["w"]) + 1 for x in cur) + len(w["w"]) > max(chars, size * 7)):
            out.append(cur)
            cur = []
        cur.append(dict(w))
    return out + ([cur] if cur else [])


def subtract(span, holes, least=1.0):
    """Parts of span=(a,b) that no hole covers."""
    parts = [span]
    for x, y in holes:
        parts = [q for a, b in parts for q in ((a, min(b, x)), (max(a, y), b)) if q[1] - q[0] >= least]
    return parts


def head_at(facts, pic, t_src):
    """Head [x, y, width] on screen at a source-file moment, or None."""
    seen = [s for s in facts["scan"] if s["faces"] and abs(s["t"] - t_src) < 1.6] or [s for s in facts["scan"] if s["faces"]]
    if not seen:
        return None
    s = min(seen, key=lambda q: abs(q["t"] - t_src))
    fx, fy, fh = s["faces"][0]
    for p in reversed([p for p in pic["panes"] if not p.get("blur")]):
        k = [q for q in p["keys"] if q[0] <= t_src + .01] or p["keys"][:1]
        _, x, y = k[-1]
        cw, ch = p["size"]
        u, v = (fx * facts["w"] - x) / cw, (fy * facts["h"] - y) / ch
        if 0 <= u <= 1 and 0 <= v <= 1:
            X, Y, PW, PH = p["dst"]
            return [round(X + u * PW), round(Y + v * PH), round(fh * facts["h"] * PH / ch * .78)]
    return None


def build(edit, facts, words, media=None):
    """-> comp. facts come from picture.look_at (times inside src.mp4), words from the transcript (source seconds)."""
    st = bank.style(edit.get("style"))
    blocks = bank.blocks()
    offset = edit["src"]["offset"]                        # src.mp4 starts at this source second
    tl = Timeline(edit["keep"])
    dur = tl.dur
    layout = edit.get("layout") or "fit"
    frame_on = (edit.get("frame") or {}).get("on", True)
    probe = picture.arrange(facts, layout, False, edit.get("crop"))
    framed = bool(frame_on and st.get("frame") and probe["hole"] and layout != "tall")
    pic = picture.arrange(facts, layout, framed, edit.get("crop")) if framed else probe
    zones, items, cues = pic["zones"], [], []
    tokens = {**st["tokens"], **(edit.get("tokens") or {})}
    sfx_on = (edit.get("sfx") or {}).get("on", True)

    def cue(t, name, gain=0):
        if sfx_on and name and 0 <= t < dur:
            cues.append({"t": round(t, 3), "name": name, "gain": gain})

    def add(id_, block, at, d, rect, z, props, **kw):
        at, d = max(0.0, at), min(d, dur - max(0.0, at))
        if d > .12:
            items.append({"id": id_, "block": block, "at": round(at, 3), "dur": round(d, 3), "rect": [round(v) for v in rect], "z": z, "props": props, **kw})

    if framed:
        add("frame", st["frame"], 0, dur, [0, 0, W, H], 0, {"hole": pic["hole"]}, bleed=0)

    # ---- graphics and effects first: hook, captions make room for them
    scenes, layers, taken, wide, no_caps = [], [], {}, [], []
    hook = edit.get("hook") or {}
    hook_secs = float(hook.get("secs") or st["hook"]["secs"]) if hook.get("text") else 0
    for g in sorted(edit.get("graphics") or [], key=lambda g: g["t"]):
        b = blocks.get(g["block"])
        if not b or not tl.has(g["t"]):
            continue
        at, lo_hi = tl.clip(g["t"]), b.get("secs") or [1.5, 4]
        d = min(max(float(g.get("dur") or lo_hi[0]), .5), 12)
        if b["kind"] == "effect":
            taker = "wide" if b.get("cover") else b.get("zone", "full")
            head = head_at(facts, pic, tl.source(at + d / 2) - offset)
            if b.get("person") and not (head and pic["layout"] in ("face", "fill")):
                continue                                   # nothing to stand in front of
            spec = {"head": head or [W // 2, int(H * .36), 300], "sfx": None}
            if d > dur - at - .05:
                d = dur - at
            for part in b.get("layers", ["front"]):
                rect = [0, 0, W, H]
                it = {"id": f"{g['id']}{'' if part == 'front' else '-back'}", "block": g["block"], "at": round(at, 3), "dur": round(d, 3), "rect": rect,
                      "z": 24, "bleed": 0, "props": g["props"], "head": spec["head"], "part": part}
                if g.get("tokens"):
                    it["tokens"] = g["tokens"]
                (layers if part == "back" else items).append(it)
            if b.get("scene"):
                sc = b["scene"]
                keys = {k: [[a, _val(v, g["props"])] for a, v in scene.resolve(ks, d)] for k, ks in sc.get("keys", {}).items()}
                scenes.append({"at": round(at, 3), "dur": round(d, 3), "keys": keys, "head": spec["head"],
                               **{k: _val(sc[k], g["props"]) for k in ("special", "color", "tone") if k in sc}})
            wide.append((at, at + d)) if b.get("cover") else None
            if b.get("captions") is False:
                no_caps.append((at, at + d))
            taken.setdefault("effects", []).append((at, at + d))
        else:
            zone = g.get("zone") or b.get("zone", "card")
            if hook_secs and zone in ("card", "low") and at < hook_secs + .15 and pic["zones"]["hook"][1] == pic["zones"]["card"][1]:
                at = hook_secs + .15                       # the headline has the first seconds for itself
            busy = [e for a, e in taken.get(zone, []) if at < e + .1 and at + d > a]
            if busy:
                at = max(busy) + .15
            if at + .9 > dur:
                continue
            taken.setdefault(zone, []).append((at, at + d))
            rect = pic["hole"] or [0, 0, W, H] if zone == "point" else zones[zone]
            add(g["id"], g["block"], at, d, rect, 25, g["props"], **({"tokens": g["tokens"]} if g.get("tokens") else {}))
        cue(at + .02, b.get("sfx"), g.get("gain", 0))

    # ---- hook
    if hook.get("text"):
        hb = hook.get("block") or st["hook"]["block"]
        hb = hb if blocks.get(hb, {}).get("kind") == "hook" else st["hook"]["block"]
        keep = hook.get("keep", bool(st["hook"].get("keep")) and bool(pic["hole"]))
        props = {"text": hook["text"], **{k: hook[k] for k in ("tag", "sub") if hook.get(k)}}
        spans = [(0.0, dur if keep else hook_secs)]
        spans = subtract(spans[0], sorted((a - .12, b + .1) for a, b in taken.get("card", []) + wide), 1.2)
        for i, (a, b) in enumerate(spans):
            add("hook" if not i else f"hook-{i + 1}", hb, a, b - a, zones["hook"], 30, props)
        cue(.02, st["sfx"].get("hook"))

    # ---- captions
    cap = edit.get("captions") or {}
    cb = cap.get("block") or st["captions"]["block"]
    cb = cb if blocks.get(cb, {}).get("kind") == "caption" else st["captions"]["block"]
    burned = facts["text"]["captions"]
    if cap.get("on", "auto") is True or cap.get("on", "auto") == "auto" and (not burned or cap.get("lines")):   # the footage has its own
        size = int(cap.get("words") or (st["captions"]["words"] if cb == st["captions"]["block"] else blocks[cb]["words"]))
        ws = retimed(cap["lines"], tl) if cap.get("lines") else spoken(words, tl, cap.get("fix"))
        gs = key_words(groups(ws, size), cap.get("keys") or ())
        hgt, z = blocks[cb]["height"], zones["caption"]
        y = z[1] + (z[3] - hgt) / 2 if cap.get("y") is None else TOP + float(cap["y"]) * (LOW - TOP - hgt)
        ctoks = {**(st["captions"].get("tokens") or {} if cb == st["captions"]["block"] else {}), **((st["captions"].get("on_frame") or {}) if framed else {}), **(cap.get("tokens") or {})}
        if cap.get("size"):
            ctoks["size"] = f"{round(82 * float(cap['size']))}px"
        for i, g in enumerate(gs):
            a = max(0, g[0]["at"] - .06)
            nxt = gs[i + 1][0]["at"] - .06 if i + 1 < len(gs) else dur
            b = min(nxt, g[-1]["end"] + .45)
            if any(a < y1 - .1 and b > x + .1 for x, y1 in no_caps):
                continue
            wsrel = [{"w": w["w"], "at": round(w["at"] - a, 3), "len": round((g[j + 1]["at"] if j + 1 < len(g) else w["end"]) - w["at"], 3), **({"k": 1} if w.get("k") else {}),
                      **({"i": w["i"]} if w["i"] is not None else {})} for j, w in enumerate(g)]
            add(f"cap-{i}", cb, a, b - a, [z[0], y, z[2], hgt], 20, {"words": wsrel}, **({"tokens": ctoks} if ctoks else {}))

    # ---- joins between kept pieces
    trans = edit.get("transition", st.get("transition"))
    joins = 0
    for (a, b, t), (c, *_) in zip(tl.segs, tl.segs[1:]):
        at = t + b - a
        if c - b >= 2.5 and trans in blocks and joins < 3:  # a real jump, not a trimmed pause
            d = blocks[trans]["secs"][0]
            add(f"tr-{joins}", trans, at - d / 2, d, [0, 0, W, H], 40, {}, bleed=0)
            cue(at - d / 2, st["sfx"].get("cut"))
            joins += 1

    end = edit.get("end") or {}
    if end.get("text") and dur > 9:
        d = min(2.6, dur * .25)
        clear = zones["card"]
        items = [i for i in items if not (i["id"].startswith("hook") and i["at"] + i["dur"] > dur - d and i["at"] >= dur - d - 1)]
        for i in items:
            if i["rect"][:2] in (zones["card"][:2], zones["hook"][:2]) and i["at"] + i["dur"] > dur - d:
                i["dur"] = round(max(.2, dur - d - i["at"] - .05), 3)
        add("end", "end-ask", dur - d, d, clear, 32, {k: end[k] for k in ("text", "cta") if end.get(k)})
        cue(dur - d, "soft")
    if edit.get("progress", st.get("progress")):
        add("progress", "progress", 0, dur, [0, 0, W, 14], 45, {}, bleed=0)
    if edit.get("handle"):
        hz = pic["hole"]
        add("handle", "handle", 0, dur, [60, (hz[1] + hz[3] - 70) if hz else LOW + 20, 500, 60], 15, {"text": edit["handle"]}, bleed=10)

    segs = [[round(a - offset, 3), round(b - offset, 3)] for a, b, _ in tl.segs]
    look = st["look"] if edit.get("look", "style") == "style" else None
    return {"v": 1, "w": W, "h": H, "fps": FPS, "dur": dur, "style": st["id"], "tokens": tokens, "items": items, "back": layers,
            "media": media or [],
            "picture": {"layout": pic["layout"], "segs": segs, "panes": [picture.on_clip(p, segs) for p in pic["panes"]], "hole": pic["hole"], "zones": zones,
                        "look": look, "size": [facts["w"], facts["h"]], "scenes": scenes, "matte": bool(layers or any(needs_matte(s) for s in scenes))},
            "sound": {"cues": sorted(cues, key=lambda c: c["t"]), "gain": st["sfx"].get("gain", -14), "music": edit.get("music"), "vo": edit.get("vo")}}


def needs_matte(s):
    return any(k in s["keys"] for k in ("dim", "blur", "mix", "sat", "psat", "pdim"))


def _val(v, props):
    """"$color|#FFD400" in a block's scene reads that prop, with a default."""
    if isinstance(v, str) and v.startswith("$"):
        name, _, default = v[1:].partition("|")
        got = props.get(name) or default
        try:
            return float(got)
        except ValueError:
            return got
    return v
