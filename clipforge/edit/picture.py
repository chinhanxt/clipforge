"""Where the footage goes in the 9:16 frame.

look_at(src) measures the clip once (faces, webcam box, camera cuts, burned-in text) -> facts, cached as facts.json.
arrange(facts, layout, framed) -> panes (source rectangle -> place on screen), free zones for text, all in plain numbers,
so the browser preview and ffmpeg draw exactly the same thing.
"""
import json
import subprocess
from pathlib import Path

import numpy as np

from ..pipeline import facecam as fc
from . import ocr

W, H = 1080, 1920
TOP, LOW = 176, 1500          # text stays between these lines: apps cover the rest with their own buttons
LAYOUTS = {
    "fit": {"name": "Giữ trọn khung", "what": "whole 16:9 picture in the middle, headline above, captions below"},
    "tall": {"name": "Khung cao", "what": "picture cropped to a tall centre window, headline above"},
    "fill": {"name": "Tràn màn hình", "what": "centre crop, full screen"},
    "face": {"name": "Bám khuôn mặt", "what": "full-screen crop that follows the speaker from shot to shot"},
    "cam": {"name": "Webcam trên, game dưới", "what": "streamer's webcam on top, gameplay below"},
    "duo": {"name": "Hai người nói", "what": "two speakers stacked"},
}
OLD = {"face-track": "face", "cam-top": "cam", "cam-big": "cam", "speaker-split": "duo", "fit-blur": "fit", "fit-black": "fit",
       "fit-zoom": "tall", "center-fill": "fill"}      # layout names of ClipForge 1


def even(n):
    return max(2, int(round(n)) // 2 * 2)


# ---------- measuring ----------
class Reel:
    """The clip as small frames in memory, decoded once; stands in for the video file in every measurement."""

    def __init__(self, video, dur, w, h, side=1280):
        self.fps = min(3.0, 240 / max(1, dur))
        self.w, self.h = (side, even(side * h / w)) if w >= side else (even(w), even(h))
        r = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "auto", "-i", str(video), "-vf", f"fps={self.fps:.4f},scale={self.w}:{self.h}:flags=area",
                            "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True)
        a = np.frombuffer(r.stdout, np.uint8)
        self.frames = a[:len(a) // (self.w * self.h * 3) * (self.w * self.h * 3)].reshape(-1, self.h, self.w, 3)
        if not len(self.frames):
            raise RuntimeError("Không đọc được hình của clip")

    def capture(self):
        return _Capture(self)


class _Capture:
    def __init__(self, reel):
        self.r, self.t = reel, 0.0

    def get(self, what):
        import cv2
        return {cv2.CAP_PROP_FRAME_COUNT: len(self.r.frames), cv2.CAP_PROP_FPS: self.r.fps, cv2.CAP_PROP_FRAME_WIDTH: self.r.w, cv2.CAP_PROP_FRAME_HEIGHT: self.r.h}.get(what, 0)

    def set(self, _, ms):
        self.t = ms / 1000

    def read(self):
        return True, self.r.frames[min(len(self.r.frames) - 1, max(0, round(self.t * self.r.fps)))].copy()

    def release(self):
        pass


def _scan(reel):
    """Per sample: time, new shot?, faces as [centre x, centre y, height] with the largest first."""
    import cv2
    det = cv2.FaceDetectorYN.create(fc.model_path(), "", (320, 320), 0.7, 0.3, 5000)
    w, h = 640, even(640 * reel.h / reel.w)
    det.setInputSize((w, h))
    out, prev = [], None
    for i, f in enumerate(reel.frames):
        small = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA)
        g = cv2.cvtColor(cv2.resize(small, (64, 36), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32)
        cut = prev is None or float(np.abs(g - prev).mean()) > 26
        prev = g
        _, fs = det.detect(small)
        faces = [[round(float(r[0] + r[2] / 2) / w, 4), round(float(r[1] + r[3] / 2) / h, 4), round(float(r[3]) / h, 4)]
                 for r in (fs if fs is not None else []) if r[3] > h * 0.035]
        out.append({"t": round(i / reel.fps, 2), "cut": bool(cut), "faces": sorted(faces, key=lambda q: -q[2])[:4]})
    return out


def look_at(video: Path, dur, cache: Path = None):
    """Everything the layout and the quality check need to know about the footage."""
    if cache and cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    import cv2
    cap = cv2.VideoCapture(str(video))
    sw, sh = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    reel = Reel(video, dur, sw, sh)
    scan = _scan(reel)
    facts = {"w": sw, "h": sh, "dur": dur, "scan": scan, "cam": None, "duo": None, "text": ocr.burned_in(reel, dur)}
    try:
        cam = fc.find_cam(reel, 0, dur)
        x, y, w, h = cam.get("box") or [0, 0, 1, 1]
        corner = w < .34 and h < .45 and (min(x, 1 - x - w) < .1) and cam.get("confidence", 0) >= .6
        if cam.get("mode") == "cam" or cam.get("mode") == "face" and corner:      # a webcam without a border still is one
            facts["cam"] = {"box": [round(float(v), 4) for v in cam["box"]], "face": [round(float(v), 4) for v in cam.get("face") or cam["box"]]}
    except Exception:  # noqa: BLE001 - a clip without a readable webcam is a normal clip
        pass
    n = max(1, len(scan))
    facts["face_share"] = round(sum(1 for s in scan if s["faces"]) / n, 2)
    facts["big_face"] = round(float(np.median([s["faces"][0][2] for s in scan if s["faces"]] or [0])), 3)
    facts["duo_share"] = round(sum(1 for s in scan if len(s["faces"]) >= 2 and s["faces"][1][2] > .55 * s["faces"][0][2]) / n, 2)
    if facts["duo_share"] > .6 and not facts["cam"]:
        frames = fc.sample_frames(reel, 0, dur, 12)
        faces = _clusters(frames)
        if len(faces) == 2:
            tracks = [fc.track_face(reel, 0, dur, f) for f in faces]
            if all(tracks):
                facts["duo"] = tracks
    if cache:
        cache.write_text(json.dumps(facts, ensure_ascii=False), encoding="utf-8")
    return facts


def _clusters(frames):
    if len(frames) < 4:
        return []
    left, out = [list(d) for d in fc.detect_faces(frames)], []
    for _ in range(2):
        face, hits = fc.stable_face(left, len(frames))
        if face is None or hits < max(3, len(frames) * .4):
            break
        out.append(face)
        x, w = face[0] + face[2] / 2, face[2]
        left = [[d for d in ds if abs(d[0] + d[2] / 2 - x) > 1.3 * w] for ds in left]
    return sorted(out, key=lambda f: f[0])


def best_layout(facts, talky, style=None):
    """Which layout suits what was measured (never the topic)."""
    if facts["w"] <= facts["h"]:
        return "fill"
    if facts["cam"]:
        return "cam"
    if facts["duo"]:
        return "duo"
    if talky and facts["face_share"] >= .7 and facts["big_face"] >= .16:
        return "face"
    return "fit"


# ---------- panes ----------
def _pane(dst, size, keys, ease=False, **kw):
    return {"dst": [even(v) if i > 1 else int(v) for i, v in enumerate(dst)], "size": [even(size[0]), even(size[1])],
            "keys": [[round(t, 3), round(x, 1), round(y, 1)] for t, x, y in keys], "ease": ease, **kw}


def _shots(facts):
    shots = []
    for s in facts["scan"]:
        if s["cut"] or not shots:
            shots.append({"t": s["t"], "faces": []})
        if s["faces"]:
            shots[-1]["faces"].append(s["faces"][0])
    out = []
    for i, s in enumerate(shots):                              # flashes shorter than a second belong to the shot before
        end = shots[i + 1]["t"] if i + 1 < len(shots) else facts["dur"]
        if out and end - s["t"] < 1.0:
            out[-1]["faces"] += s["faces"]
        else:
            out.append(s)
    out[0]["t"] = 0.0
    return out


def arrange(facts, layout, framed=False, crop=None, blur=True):
    """-> {"layout", "panes", "hole", "zones": {hook, card, low, caption}}. crop shifts the picture: {"x": -1..1, "zoom": 1..3}."""
    sw, sh = facts["w"], facts["h"]
    crop = crop or {}
    zoom, dx = max(1.0, float(crop.get("zoom") or 1)), float(crop.get("x") or 0)
    full = {"hook": [60, TOP, 960, 400], "card": [90, TOP, 900, 420], "low": [60, 1010, 820, 190], "caption": [110, 1225, 860, 250]}
    if layout == "cam" and not facts["cam"] or layout == "duo" and not facts["duo"] or layout == "face" and not facts["face_share"]:
        layout = "fit" if sw > sh else "fill"
    if sw <= sh and layout in ("fit", "tall"):
        layout = "fill"

    if layout in ("fit", "tall"):
        cw = sw / zoom if layout == "fit" else min(sw, sh * 1080 / 980) / zoom
        ch = min(sh, cw * sh / sw) if layout == "fit" else sh / zoom
        ph = even(W * ch / cw)
        y0 = (640 if ph <= 660 else max(TOP + 300, 1338 - ph)) if layout == "fit" else 470
        if ph > 780:
            y0 = min(y0, LOW - 190 - ph) if LOW - 190 - ph > TOP + 220 else TOP + 240
        x = min(max(0, (sw - cw) / 2 * (1 + dx)), sw - cw)
        fg = _pane([0, y0, W, ph], [cw, ch], [[0, x, (sh - ch) / 2]])
        panes = [fg]
        if not framed and blur:
            bw = sh * W / H
            panes.insert(0, _pane([0, 0, W, H], [bw, sh], [[0, (sw - bw) / 2, 0]], blur=30, dim=.34))
        bottom = y0 + ph
        under = LOW - bottom
        cap = [70, bottom + 14, 940, max(150, min(236, under - 14))] if under >= 164 else [110, bottom - 250, 860, 230]
        zones = {"hook": [60, TOP, 960, y0 - TOP - 26], "card": [80, TOP, 920, y0 - TOP - 26], "low": [44, bottom - 216, 860, 176], "caption": cap}
        return {"layout": layout, "panes": panes, "hole": [0, y0, W, ph], "zones": zones}

    if layout == "cam":
        x, y, w, h = facts["cam"]["box"]
        top = 768
        cw, ch = sw * w, sh * h                                 # webcam panel, cover-fitted around the face
        k = min(cw / W, ch / top)
        pw, ph = W * k, top * k
        fx, fy, fw, fh = facts["cam"]["face"]
        px = min(max(sw * x, (fx + fw / 2) * sw - pw / 2), sw * (x + w) - pw)
        py = min(max(sh * y, (fy + fh * .45) * sh - ph * .45), sh * (y + h) - ph)
        gw = min(sw, sh * W / (H - top)) / zoom
        gh = gw * (H - top) / W
        left, right = x * sw, (1 - x - w) * sw
        gx = (sw - gw) / 2 + dx * (sw - gw) / 2
        if not dx:                                               # keep the webcam out of the gameplay half when there is room
            if x + w / 2 < .5 and right >= gw:
                gx = max(gx, min(sw - gw, (x + w + .012) * sw))
            elif x + w / 2 >= .5 and left >= gw:
                gx = min(gx, max(0, (x - .012) * sw - gw))
        panes = [_pane([0, 0, W, top], [pw, ph], [[0, px, py]]), _pane([0, top, W, H - top], [gw, gh], [[0, min(max(0, gx), sw - gw), (sh - gh) / 2]])]
        zones = {"hook": [60, 880, 960, 360], "card": [90, 880, 900, 380], "low": [50, 1290, 820, 176], "caption": [80, top - 110, 920, 220]}
        return {"layout": layout, "panes": panes, "hole": None, "zones": zones}

    if layout == "duo":
        half, panes = H // 2, []
        for i, track in enumerate(facts["duo"]):
            size = float(np.median([k["size"] for k in track])) * sh
            ch = min(size / .36, sh, sw * half / W)
            cw = ch * W / half
            keys = [[k["t"], min(max(0, k["cx"] * sw - cw / 2), sw - cw), min(max(0, k["cy"] * sh - .46 * ch), sh - ch)] for k in track[::2] or track]
            panes.append(_pane([0, i * half, W, half], [cw, ch], keys, ease=True))
        return {"layout": layout, "panes": panes, "hole": None, "zones": {**full, "caption": [80, half - 115, 920, 230], "low": [60, 1300, 820, 176], "hook": [60, 1120, 960, 330], "card": [90, 1120, 900, 350]}}

    # full screen: a 9:16 window that sits on the face of each shot, or in the middle
    cw = min(sw, sh * W / H) / zoom
    ch = cw * H / W
    if layout == "face":
        shots = _shots(facts)
        keys, tops = [], []
        for s in shots:
            q = np.median(np.array(s["faces"]), 0) if s["faces"] else [.5, .42, 0]
            y = min(max(0, q[1] * sh - .4 * ch), sh - ch)
            keys.append([s["t"], min(max(0, q[0] * sw - cw / 2 + dx * cw / 2), sw - cw), y])
            if s["faces"]:
                tops.append(((q[1] - q[2] * .72) * sh - y) / ch * H)
        head = min(tops) if tops else H * .3
        zones = dict(full)
        if head - TOP >= 250:                                   # room above the head
            zones["hook"] = [60, TOP, 960, int(min(420, head - TOP - 10))]
            zones["card"] = [90, TOP, 900, int(min(430, head - TOP - 10))]
        else:                                                   # no room: text goes to the chest, captions keep the bottom
            zones["hook"], zones["card"] = [60, 860, 960, 340], [90, 850, 900, 350]
        return {"layout": layout, "panes": [_pane([0, 0, W, H], [cw, ch], keys)], "hole": None, "zones": zones}
    x = (sw - cw) / 2 * (1 + dx)
    return {"layout": "fill", "panes": [_pane([0, 0, W, H], [cw, ch], [[0, min(max(0, x), sw - cw), (sh - ch) / 2]])], "hole": None, "zones": full}


# ---------- the same panes for ffmpeg ----------
def _expr(keys, i, ease):
    """Piecewise value of keys[n][i] over t; steps, or straight lines between keys when ease."""
    if len(keys) == 1:
        return f"{keys[0][i]:.1f}"
    e = f"{keys[-1][i]:.1f}"
    for a, b in zip(keys[-2::-1], keys[:0:-1]):
        v = f"{a[i]:.1f}+({b[i] - a[i]:.2f})*(t-{a[0]:.3f})/{max(.001, b[0] - a[0]):.3f}" if ease else f"{a[i]:.1f}"
        e = f"if(lt(t\\,{b[0]:.3f})\\,{v}\\,{e})"
    return e


def on_clip(pane, segs):
    """Pane keys measured in file time -> clip time, through the kept pieces [[from, to], ...]."""
    ks, ease, out, t0 = pane["keys"], pane["ease"], [], 0.0

    def at(t):
        i = max([j for j, k in enumerate(ks) if k[0] <= t + 1e-3] or [0])
        if not ease or i + 1 >= len(ks):
            return ks[i][1:]
        a, b = ks[i], ks[i + 1]
        f = min(1, max(0, (t - a[0]) / max(1e-3, b[0] - a[0])))
        return [round(a[1] + f * (b[1] - a[1]), 1), round(a[2] + f * (b[2] - a[2]), 1)]
    for a, b in segs:
        out.append([round(t0, 3), *at(a)])
        out += [[round(t0 + k[0] - a, 3), *k[1:]] for k in ks if a + .02 < k[0] < b]
        if ease:
            out.append([round(t0 + b - a - .001, 3), *at(b)])
        t0 += b - a
    slim = out[:1]
    for i, k in enumerate(out[1:], 1):                         # drop keys that change nothing
        if k[1:] != slim[-1][1:] or (ease and i + 1 < len(out) and out[i + 1][1:] != k[1:]):
            slim.append(k)
    return {**pane, "keys": slim}


def graph(picture, look=None, fps=30, matte=None):
    """ffmpeg filters [0:v] -> [pic]: join the kept pieces, crop and place every pane. matte=(w, h): the same for the matte."""
    segs, panes, out = picture["segs"], picture["panes"], []
    kx = ky = 1
    if matte:
        kx, ky = matte[0] / picture["size"][0], matte[1] / picture["size"][1]
        panes = [p for p in panes if not p.get("blur")]
    k = len(segs)
    if k == 1:
        out.append(f"[0:v]trim={segs[0][0]:.3f}:{segs[0][1]:.3f},setpts=PTS-STARTPTS,fps={fps}[c]")
    else:
        out.append(f"[0:v]split={k}" + "".join(f"[s{i}]" for i in range(k)))
        out += [f"[s{i}]trim={a:.3f}:{b:.3f},setpts=PTS-STARTPTS[t{i}]" for i, (a, b) in enumerate(segs)]
        out.append("".join(f"[t{i}]" for i in range(k)) + f"concat=n={k}:v=1:a=0,fps={fps}[c]")
    out.append(f"[c]{look + ',' if look else ''}split={len(panes)}" + "".join(f"[p{i}]" for i in range(len(panes))))
    out.append(f"color=black:s={W}x{H}:r={fps}[b0]")
    for i, p in enumerate(panes):
        x, y, w, h = p["dst"]
        keys = [[t, a * kx, b * ky] for t, a, b in p["keys"]]
        cw, ch = even(p["size"][0] * kx), even(p["size"][1] * ky)
        f = f"[p{i}]crop={cw}:{ch}:{_expr(keys, 1, p['ease'])}:{_expr(keys, 2, p['ease'])}"
        if p.get("blur"):
            f += f",scale={even(w / 6)}:{even(h / 6)},gblur=sigma={p['blur'] / 5:.1f},eq=brightness={-p.get('dim', 0) / 3:.2f},scale={w}:{h}:flags=bicubic"
        else:
            f += f",scale={w}:{h}:flags=bicubic"
        out.append(f + f",setsar=1[q{i}]")
        out.append(f"[b{i}][q{i}]overlay={x}:{y}:shortest=1[b{i + 1}]")
    out.append(f"[b{len(panes)}]null[pic]")
    return ";".join(out)
