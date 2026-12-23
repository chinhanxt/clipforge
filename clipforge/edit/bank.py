"""The template bank: blocks/<id>/block.json and styles/<id>/style.json, checked and indexed. Drop a folder in and it is there."""
import json
import logging
import re

from ..config import DATA, ROOT

log = logging.getLogger("clipforge.bank")
KINDS = {"hook", "caption", "graphic", "frame", "transition", "end", "extra", "effect"}
_cache = {}


def _load(folder, name, check):
    out = {}
    for f in [*sorted((ROOT / folder).glob(f"*/{name}")), *sorted((DATA / folder).glob(f"*/{name}"))]:      # data/ = the owner's own
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            if d.get("id") != f.parent.name:
                raise ValueError(f"id '{d.get('id')}' phải trùng tên thư mục")
            check(d, f)
            out[d["id"]] = d
        except (ValueError, KeyError) as e:
            log.error("bỏ qua %s: %s", f, e)
    return out


def _check_block(b, f):
    if b.get("kind") not in KINDS or not b.get("name") or not b.get("what"):
        raise ValueError("cần kind, name, what")
    if not (f.parent / "block.js").exists():
        raise ValueError("thiếu block.js")


def blocks():
    if "blocks" not in _cache:
        _cache["blocks"] = _load("blocks", "block.json", _check_block)
    return _cache["blocks"]


def styles():
    def check(s, _):
        b = blocks()
        for want, kind in ((s["hook"]["block"], "hook"), (s["captions"]["block"], "caption"), (s.get("frame"), "frame"), (s.get("transition"), "transition")):
            if want and b.get(want, {}).get("kind") != kind:
                raise ValueError(f"không có {kind} '{want}'")
        for g in s["graphics"]:
            if b.get(g, {}).get("kind") != "graphic":
                raise ValueError(f"không có graphic '{g}'")
    if "styles" not in _cache:
        _cache["styles"] = _load("styles", "style.json", check)
    return _cache["styles"]


def reload():
    _cache.clear()
    return blocks(), styles()


def style(sid):
    return styles().get(sid) or styles()["card"]


# ---------- props: the only thing a model or a user writes into a block ----------
def clean_text(v, limit):
    t = " ".join(str(v or "").split())
    return t if len(t.replace("*", "")) <= limit else None


def check_props(block, props):
    """-> (clean props, [problems]). Unknown keys are dropped, texts must fit, numbers must be in range."""
    out, bad = {}, []
    for k, p in (block.get("props") or {}).items():
        v, kind = (props or {}).get(k), p["type"]
        if v in (None, "", []):
            if p.get("need"):
                bad.append(f'"{k}" is missing')
            continue
        if kind in ("text", "rich"):
            t = clean_text(v, p["max"])
            if t is None:
                bad.append(f'"{k}" is longer than {p["max"]} characters')
            else:
                out[k] = t if kind == "rich" else t.replace("*", "")
        elif kind == "number":
            try:
                n = float(str(v).strip().rstrip("%"))
            except ValueError:
                bad.append(f'"{k}" must be a number')
                continue
            out[k] = round(min(p.get("max", n), max(p.get("min", n), n)), 2)
        elif kind == "choice":
            if v in p["of"]:
                out[k] = v
            elif p.get("need"):
                bad.append(f'"{k}" must be one of {p["of"]}')
        elif kind == "color":
            if re.fullmatch(r"#[0-9a-fA-F]{6}", str(v)):
                out[k] = str(v)
        elif kind == "icon":
            out[k] = str(v)[:40]
        elif kind == "list":
            items = [clean_text(x, p["each"]) for x in v] if isinstance(v, list) else []
            if len(items) < p["min"] or None in items or "" in items:
                bad.append(f'"{k}" needs {p["min"]}-{p["max"]} short texts (max {p["each"]} characters each)')
            else:
                out[k] = items[:p["max"]]
        elif kind == "rows":
            rows = v if isinstance(v, list) else []
            good = []
            for i, r in enumerate(rows[:p["max"]], 1):
                c, b = check_props({"props": p["of"]}, r if isinstance(r, dict) else {})
                bad += [f'"{k}" row {i}: {x}' for x in b]
                good.append(c)
            if len(good) < p["min"]:
                bad.append(f'"{k}" needs {p["min"]}-{p["max"]} rows')
            else:
                out[k] = good
    return out, bad
