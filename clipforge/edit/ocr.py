"""Text that is already burned into the footage: captions of the original editor, watermarks, HUD.

PP-OCR's text detector (Apache-2.0) finds text lines on a dozen frames. A line that keeps its place but changes its
pixels is a caption track; a line that never changes is a watermark or HUD. No characters are read: position is enough
to keep our own captions away from it, or to leave them out.
"""
import threading
import urllib.request

import numpy as np

from ..config import ROOT

URL = "https://github.com/opencv/opencv_zoo/raw/main/models/text_detection_ppocr/text_detection_cn_ppocrv3_2023may.onnx"
MODEL = ROOT / "assets" / "models" / "text_detection_cn_ppocrv3_2023may.onnx"
_local = threading.local()


def _net(w, h):
    import cv2
    if not MODEL.exists() or MODEL.stat().st_size < 1_000_000:
        MODEL.parent.mkdir(parents=True, exist_ok=True)
        tmp = MODEL.with_suffix(".part")
        urllib.request.urlretrieve(URL, tmp)
        tmp.replace(MODEL)
    if getattr(_local, "size", None) != (w, h):
        n = cv2.dnn.TextDetectionModel_DB(str(MODEL))
        n.setBinaryThreshold(.3).setPolygonThreshold(.55).setMaxCandidates(120).setUnclipRatio(1.8)
        n.setInputParams(1 / 255, (w, h), (122.67891434, 116.66876762, 104.00698793))
        _local.net, _local.size = n, (w, h)
    return _local.net


def lines(frame):
    """Text lines of one BGR frame -> [[x, y, w, h]] as fractions of the frame."""
    import cv2
    H, W = frame.shape[:2]
    w = 736 if W >= H else 416
    h = max(32, round(w * H / W / 32) * 32)
    quads, _ = _net(w, h).detect(cv2.resize(frame, (w, h)))
    out = []
    for q in quads:
        q = np.array(q, np.float32)
        x, y = q.min(0)
        X, Y = q.max(0)
        bw, bh = (X - x) / w, (Y - y) / h
        if bh > .018 and bw * w > 1.2 * bh * h:
            out.append([round(float(v), 4) for v in (max(0, x / w), max(0, y / h), bw, bh)])
    return out


def _frames(video, dur, n):
    import cv2
    cap = video.capture() if hasattr(video, "capture") else cv2.VideoCapture(str(video))
    for i in range(n):
        t = dur * (i + .5) / n
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, f = cap.read()
        if ok:
            yield t, f if f.shape[1] <= 1280 else cv2.resize(f, (1280, round(1280 * f.shape[0] / f.shape[1])))
    cap.release()


def burned_in(video, dur, n=14):
    """-> {"captions": {"y": [top, bottom], "x": [left, right], "share"} | None, "static": [[x,y,w,h]], "busy": 0..1}"""
    import cv2
    seen, thumbs = [], []
    for _, f in _frames(video, dur, n):
        seen.append(lines(f))
        thumbs.append(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY))
    k = len(seen)
    if k < 3:
        return {"captions": None, "static": [], "busy": 0}

    def patch(i, b):
        g = thumbs[i]
        H, W = g.shape
        x, y, w, h = b
        p = g[int(y * H):max(int(y * H) + 2, int((y + h) * H)), int(x * W):max(int(x * W) + 2, int((x + w) * W))]
        return cv2.resize(p, (64, 16)).astype(np.float32)

    static, moving = [], []
    for i, bs in enumerate(seen):
        for b in bs:
            same = 0
            for j in range(k):
                if j != i and any(abs(c[0] - b[0]) < .02 and abs(c[1] - b[1]) < .015 and abs(c[2] - b[2]) < .04 for c in seen[j]):
                    a, d = patch(i, b), patch(j, b)
                    same += float(np.corrcoef(a.ravel(), d.ravel())[0, 1]) > .75
            (static if same >= .5 * (k - 1) else moving).append((i, b))
    fixed = []
    for _, b in static:
        if not any(abs(c[0] - b[0]) < .03 and abs(c[1] - b[1]) < .02 for c in fixed):
            fixed.append(b)

    # captions: big enough, centred, in the same band again and again
    big = [(i, b) for i, b in moving if b[3] >= .03 and b[2] >= .05 and abs(b[0] + b[2] / 2 - .5) < .07]
    best = None
    for _, seed in big:
        mid = seed[1] + seed[3] / 2
        hit = [(i, b) for i, b in big if abs(b[1] + b[3] / 2 - mid) < .055]
        share = len({i for i, _ in hit}) / k
        share *= min(1, float(np.median([b[3] for _, b in hit])) / .05)      # big lines are captions, small ones are menus
        if best is None or share > best[0]:
            best = (share, [b for _, b in hit])
    caps = None
    if best and best[0] >= .35:
        bs = np.array(best[1])
        caps = {"y": [round(float(np.percentile(bs[:, 1], 10)), 3), round(float(np.percentile(bs[:, 1] + bs[:, 3], 90)), 3)],
                "x": [round(float(np.percentile(bs[:, 0], 5)), 3), round(float(np.percentile(bs[:, 0] + bs[:, 2], 95)), 3)], "share": round(best[0], 2)}
    return {"captions": caps, "static": fixed[:12], "busy": round(sum(1 for b in seen if b) / k, 2)}
