"""A clip on disk: data/jobs/<job>/clips/<nn>/ holds src.mp4 (the footage with a few seconds around it), facts.json,
edit.json, its versions, and small files for the studio. Everything a clip needs to be edited again without a download."""
import json
import subprocess
import threading
import time
from pathlib import Path

import cv2

from .. import db
from ..config import JOBS
from . import bank, compile as comp_, export, matte, picture, sfx

PAD = 4.0
_locks, _guard, _saving = {}, threading.Lock(), threading.RLock()     # a render holds the clip's lock for minutes; saving never waits for it


class NoSource(RuntimeError):
    pass


def folder(clip):
    return JOBS / clip["job_id"] / "clips" / f"{clip['idx']:02d}"


def lock(clip):
    with _guard:
        return _locks.setdefault(clip["id"], threading.RLock())


def _json(p, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def words(clip):
    """Transcript of the job, each word with its index "i"."""
    t = _json(JOBS / clip["job_id"] / "transcript.json", {"words": []})
    return [{**w, "i": i} for i, w in enumerate(t["words"])]


def cut_source(clip, source: Path, total=None):
    """Footage of the clip out of the job's source, re-encoded with a keyframe every second."""
    d = folder(clip)
    d.mkdir(parents=True, exist_ok=True)
    out, a = d / "src.mp4", max(0.0, clip["start"] - PAD)
    b = min(total or 1e9, clip["end"] + PAD)
    venc = ["-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", "20", "-b:v", "0"] if export._nvenc() else ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18"]
    tmp = d / "src.part.mp4"
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", str(source), "-map", "0:v:0", "-map", "0:a:0?", "-vf", "fps=30,scale='min(1920,iw)':-2,format=yuv420p",
                        *venc, "-g", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(tmp)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-300:])
    tmp.replace(out)
    (d / "facts.json").unlink(missing_ok=True)
    (d / "src.json").write_text(json.dumps({"offset": round(a, 3), "dur": duration(out)}))
    return out


def duration(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True, check=True).stdout)


def facts(clip):
    d = folder(clip)
    if not (d / "src.mp4").exists():
        raise NoSource("Clip này chưa có cảnh gốc trên máy")
    return picture.look_at(d / "src.mp4", _json(d / "src.json")["dur"], d / "facts.json")


def media(clip, f):
    """Eight stills of the footage, for effects that show pictures."""
    d = folder(clip)
    files = [d / f"m{i}.jpg" for i in range(8)]
    if not files[-1].exists():
        x = f["cam"]["box"] if f.get("cam") else None
        cap = cv2.VideoCapture(str(d / "src.mp4"))
        for i, p in enumerate(files):
            cap.set(cv2.CAP_PROP_POS_MSEC, (f["dur"] * (i + .5) / 8) * 1000)
            ok, im = cap.read()
            if ok:
                h, w = im.shape[:2]
                cw = min(w, int(h * .66))
                near = min(f["scan"], key=lambda s: abs(s["t"] - f["dur"] * (i + .5) / 8))
                cx = near["faces"][0][0] * w if near["faces"] and not x else w / 2
                a = int(min(max(0, cx - cw / 2), w - cw))
                cv2.imwrite(str(p), cv2.resize(im[:, a:a + cw], (400, 600), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 82])
        cap.release()
    return [str(p) for p in files if p.exists()]


def proxy(clip):
    """Light copy for the browser preview: 540 lines, quick to seek; the cut-out sits under the picture when there is one."""
    d = folder(clip)
    m, note = d / "matte.mp4", _json(d / "matte.json")
    want = "stack" if m.exists() else "plain"
    out, tag = d / "proxy.mp4", d / "proxy.json"
    key = {"kind": want, "matte": note, "src": int((d / "src.mp4").stat().st_mtime)}
    if out.exists() and _json(tag) == key:
        return key
    f = facts(clip)
    w, h = (960, picture.even(960 * f["h"] / f["w"])) if f["w"] >= f["h"] else (picture.even(960 * f["w"] / f["h"]), 960)
    flt = f"[0:v]scale={w}:{h}[a]" + (f";[1:v]scale={w}:{h}[b];[a][b]vstack=shortest=1[v]" if want == "stack" else ";[a]null[v]")
    tmp = d / "proxy.part.mp4"
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(d / "src.mp4"), *(["-i", str(m)] if want == "stack" else []), "-filter_complex", flt, "-map", "[v]", "-map", "0:a?",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-g", "15", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(tmp)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-300:])
    tmp.replace(out)
    tag.write_text(json.dumps(key))
    return key


# ---------- edit.json ----------
def load(clip):
    return _json(folder(clip) / "edit.json")


def versions(clip):
    out = []
    for p in sorted((folder(clip) / "versions").glob("*.json")):
        v = _json(p, {})
        out.append({"n": int(p.stem), "note": v.get("note", ""), "by": v.get("by", ""), "at": p.stat().st_mtime})
    return out


def save(clip, edit, note="", by="bạn"):
    """Write edit.json and remember it as a new version."""
    d = folder(clip) / "versions"
    with _saving:
        d.mkdir(parents=True, exist_ok=True)
        last = max([int(p.stem) for p in d.glob("*.json")] or [0])
        edit = {**edit, "rev": last + 1}
        (d / f"{last + 1:03d}.json").write_text(json.dumps({"note": note, "by": by, "edit": edit}, ensure_ascii=False), encoding="utf-8")
        tmp = d.parent / "edit.part"
        tmp.write_text(json.dumps(edit, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(d.parent / "edit.json")
        hook = (edit.get("hook") or {}).get("text", "").replace("*", "")
        db.update("clips", clip["id"], hook=hook, style=edit.get("style"), rev=last + 1)
    return edit


def restore(clip, n):
    v = _json(folder(clip) / "versions" / f"{n:03d}.json")
    if not v:
        raise KeyError(f"không có phiên bản {n}")
    return save(clip, v["edit"], f"Quay lại bản {n}")


def check(edit, clip):
    """Refuse an edit that cannot be drawn; -> list of problems in plain words."""
    bad, b = [], bank.blocks()
    if edit.get("style") not in bank.styles():
        bad.append(f"không có phong cách '{edit.get('style')}'")
    if edit.get("layout") not in picture.LAYOUTS:
        bad.append(f"không có bố cục '{edit.get('layout')}'")
    keep = edit.get("keep")
    if not isinstance(keep, list) or not keep or any(len(k) != 2 or k[1] <= k[0] for k in keep):
        bad.append("keep phải là các cặp [từ, đến]")
    elif sum(y - x for x, y in keep) < 2:
        bad.append("clip phải dài ít nhất 2 giây")
    src = _json(folder(clip) / "src.json")
    if src and isinstance(keep, list) and not bad:
        lo, hi = src["offset"], src["offset"] + src["dur"]
        edit["keep"] = [[max(lo, x), min(hi, y)] for x, y in keep if min(hi, y) - max(lo, x) > .1]
        if not edit["keep"]:
            bad.append("đoạn giữ lại nằm ngoài cảnh gốc")
    seen = set()
    for g in edit.get("graphics") or []:
        if g.get("block") not in b or b[g["block"]]["kind"] not in ("graphic", "effect"):
            bad.append(f"không có mẫu '{g.get('block')}'")
            continue
        g["props"], problems = bank.check_props(b[g["block"]], g.get("props"))
        bad += [f"{g['block']}: {p}" for p in problems]
        if not g.get("id") or g["id"] in seen:
            g["id"] = f"g{int(time.time() * 1000) % 10 ** 8}{len(seen)}"
        seen.add(g["id"])
        g["t"] = float(g.get("t", 0))
    h = edit.get("hook") or {}
    if h.get("block") and b.get(h["block"], {}).get("kind") != "hook":
        bad.append(f"không có mẫu tiêu đề '{h['block']}'")
    c = edit.get("captions") or {}
    if c.get("block") and b.get(c["block"], {}).get("kind") != "caption":
        bad.append(f"không có mẫu phụ đề '{c['block']}'")
    return bad


def build(clip, edit=None):
    f = facts(clip)
    edit = edit or load(clip)
    return comp_.build(edit, f, words(clip), media(clip, f))


def matte_spans(comp):
    """Seconds of src.mp4 where the speaker has to be cut out."""
    p, need = comp["picture"], [(i["at"], i["at"] + i["dur"]) for i in comp["back"]]
    need += [(s["at"], s["at"] + s["dur"]) for s in p["scenes"] if comp_.needs_matte(s)]
    out, t = [], 0.0
    for a, b in p["segs"]:
        for x, y in need:
            lo, hi = max(x, t), min(y, t + b - a)
            if hi > lo:
                out.append([a + lo - t, a + hi - t])
        t += b - a
    return out


def ready_matte(clip, comp, progress=None):
    spans, d = matte_spans(comp), folder(clip)
    if not spans:
        return None
    return matte.make(d / "src.mp4", d / "matte.mp4", *comp["picture"]["size"], spans, progress)


def render(clip, out: Path, progress=None, edit=None):
    comp = build(clip, edit)
    m = ready_matte(clip, comp, lambda f: progress and progress(f * .25))
    export.export(comp, folder(clip) / "src.mp4", out, m, lambda f: progress and progress(.25 + .75 * f if m else f))
    return comp


def cue_file(name):
    """One sound effect as a wav for the browser."""
    import wave
    p = JOBS.parent / "sfx" / f"{name}.wav"
    if not p.exists():
        p.parent.mkdir(exist_ok=True)
        with wave.open(str(p), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(sfx.SR)
            w.writeframes((sfx.sound(name) * 32000).astype("<i2").tobytes())
    return p
