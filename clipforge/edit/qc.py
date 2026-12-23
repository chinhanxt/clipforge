"""Checks a finished clip the way an editor would: black or frozen picture, loudness, text off the edge or over a face,
words cut in half. Findings are plain sentences with a time; fix() repairs what can be repaired without asking."""
import re
import subprocess
from pathlib import Path

from .compile import head_at
from .picture import W
from .stage import Overlay


def _ff(args):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args], capture_output=True, text=True, errors="replace").stderr


def file_checks(path: Path, dur):
    out = []
    log = _ff(["-i", str(path), "-vf", "scale=360:-2,blackdetect=d=0.5:pix_th=0.06,freezedetect=n=-58dB:d=2.5", "-af", "ebur128=peak=true", "-f", "null", "-"])
    for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", log):
        out.append({"level": "warn", "t": float(a), "msg": f"Màn hình đen {float(b) - float(a):.1f} giây", "kind": "black"})
    for a in re.findall(r"freeze_start: ([\d.]+)", log):
        out.append({"level": "note", "t": float(a), "msg": "Hình đứng yên hơn 2,5 giây", "kind": "freeze"})
    loud = re.findall(r"I:\s+(-?[\d.]+) LUFS", log)
    peak = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", log)
    if loud and float(loud[-1]) < -40:
        out.append({"level": "bad", "t": 0, "msg": "Clip gần như không có tiếng", "kind": "silent"})
    elif loud and not -17 <= float(loud[-1]) <= -11:
        out.append({"level": "warn", "t": 0, "msg": f"Âm lượng {loud[-1]} LUFS, lệch chuẩn −14", "kind": "loud"})
    if peak and float(peak[-1]) > 0:
        out.append({"level": "warn", "t": 0, "msg": "Tiếng bị vỡ ở đỉnh", "kind": "peak"})
    return out


def layout_checks(comp, facts):
    """Text boxes measured in the real renderer, against the frame edges and the speaker's face."""
    out, pic = [], comp["picture"]
    items = [i for i in comp["items"] if not i["id"].startswith(("cap-", "frame", "tr-", "progress", "handle"))]
    caps = [i for i in comp["items"] if i["id"].startswith("cap-")]
    sample = items + caps[::max(1, len(caps) // 6)]
    if not sample:
        return out
    with Overlay(comp, pages=1) as o:
        for it in sample:
            t = it["at"] + it["dur"] * .55
            box = next((b for b in o.boxes(t) if b["id"] == it["id"]), None)
            if not box:
                continue
            x, y, w, h = box["box"]
            if x < 8 or x + w > W - 8 or y < 40 or y + h > 1880:
                out.append({"level": "warn", "t": round(t, 1), "item": it["id"], "msg": f"Chữ của '{it['block']}' sát mép khung", "kind": "edge"})
            if "head" in it or it["id"].startswith("cap-"):
                continue                                       # effects place themselves around the head
            t0, src = 0.0, None
            for a, b in pic["segs"]:
                if t < t0 + b - a:
                    src = a + t - t0
                    break
                t0 += b - a
            head = head_at(facts, pic, src) if src is not None else None
            if head and head[2] > 150:
                hx, hy, hw = head
                ox = max(0, min(x + w, hx + hw * .5) - max(x, hx - hw * .5))
                oy = max(0, min(y + h, hy + hw * .6) - max(y, hy - hw * .55))
                if ox * oy > .3 * hw * hw * 1.15:
                    out.append({"level": "bad", "t": round(t, 1), "item": it["id"], "msg": f"'{it['block']}' che mặt người nói", "kind": "face"})
    return out


def speech_checks(edit, words):
    out = []
    a, b = edit["keep"][0][0], edit["keep"][-1][1]
    for w in words:
        if w["s"] + .12 < a < w["e"] - .05:
            out.append({"level": "warn", "t": 0, "msg": f"Mở đầu cắt ngang chữ “{w['w']}”", "kind": "cut-in", "word": w["i"]})
        if w["s"] + .05 < b < w["e"] - .08:
            out.append({"level": "warn", "t": 0, "msg": f"Kết thúc cắt ngang chữ “{w['w']}”", "kind": "cut-out", "word": w["i"]})
    return out


def fix(edit, words, findings):
    """-> (edit, [what was repaired])."""
    done, by = [], {w["i"]: w for w in words}
    for f in findings:
        if f["kind"] == "cut-in":
            edit["keep"][0][0] = round(by[f["word"]]["s"] - .06, 2)
            done.append("Nới đầu clip cho trọn chữ")
        elif f["kind"] == "cut-out":
            edit["keep"][-1][1] = round(by[f["word"]]["e"] + .12, 2)
            done.append("Nới cuối clip cho trọn chữ")
        elif f["kind"] == "face":
            gone = f["item"]
            if gone.startswith("hook"):
                edit.setdefault("hook", {})["keep"] = False
            else:
                edit["graphics"] = [g for g in edit["graphics"] if g["id"] != gone]
            done.append("Bỏ đồ hoạ che mặt")
    return edit, done
