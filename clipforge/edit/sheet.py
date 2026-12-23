"""Contact sheets of the style packs and blocks over neutral pictures: python -m clipforge.edit.sheet out.jpg [style ...]"""
import sys

import cv2
import numpy as np

from ..config import ROOT
from . import bank
from .stage import Overlay

SAY = {"en": "nobody expected *him* to walk out *alive* that night".split()}


def words(lang="en", at=0.0, step=.3, n=8):
    return [{"w": w.strip("*"), "at": round(at + i * step, 2), "len": step, "k": int("*" in w)} for i, w in enumerate(SAY[lang][:n])]


def demo(style, seconds=12):
    """One composition that walks through everything a style has."""
    b, items = bank.blocks(), []
    cap = style["captions"]
    size = cap.get("words", 4)
    t = 0.0
    while t < seconds - 2.4:
        ws = words()
        for i in range(0, len(ws), size):
            g = ws[i:i + size]
            t0 = g[0]["at"]
            dur = g[-1]["at"] + g[-1]["len"] - t0
            items.append({"id": f"c{len(items)}", "block": cap["block"], "at": round(t + t0, 2), "dur": round(dur, 2), "z": 20, "rect": [60, 1262, 960, b[cap["block"]].get("height", 230)],
                          "tokens": cap.get("tokens"), "props": {"words": [{**w, "at": round(w["at"] - t0, 2)} for w in g]}})
        t += 2.4
    if style.get("frame"):
        items.append({"id": "frame", "block": style["frame"], "at": 0, "dur": seconds, "z": 0, "rect": [0, 0, 1080, 1920], "bleed": 0, "props": {"hole": [0, 640, 1080, 608]}})
    h = style["hook"]
    items.append({"id": "hook", "block": h["block"], "at": 0, "dur": 3, "z": 30, "rect": [60, 176, 960, 430], "props": b[h["block"]]["demo"]})
    g = style["graphics"]
    for k in range(2):
        items.append({"id": f"g{k}", "block": g[k], "at": 3.2 + 3 * k, "dur": 2.8, "z": 25, "rect": [90, 176, 900, 430], "props": b[g[k]]["demo"]})
    if style.get("transition"):
        items.append({"id": "tr", "block": style["transition"], "at": 9.2, "dur": b[style["transition"]]["secs"][0], "z": 40, "rect": [0, 0, 1080, 1920], "bleed": 0, "props": {}})
    items.append({"id": "end", "block": "end-ask", "at": 9.9, "dur": 2.1, "z": 30, "rect": [80, 176, 920, 430], "props": b["end-ask"]["demo"]})
    return {"w": 1080, "h": 1920, "fps": 30, "dur": seconds, "tokens": style["tokens"], "items": items}


def picture(name, full):
    im = cv2.imread(str(ROOT / "web/scenes" / name))[..., ::-1]
    W, H = (1080, 1920) if full else (1080, 608)
    k = max(W / im.shape[1], H / im.shape[0])
    im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    y, x = (im.shape[0] - H) // 2, (im.shape[1] - W) // 2
    return im[y:y + H, x:x + W]


def over(pic, rgba):
    a = rgba[..., 3:].astype(np.float32) / 255
    return (rgba[..., :3] * a + pic * (1 - a)).astype(np.uint8)


def sheet(ids, times=(.22, 1.9, 4.6, 7.6, 9.45, 11.4), scale=.25):
    rows = []
    for sid in ids:
        st = bank.style(sid)
        pic = np.zeros((1920, 1080, 3), np.uint8)
        pic[640:1248] = picture("game.webp", False)
        with Overlay(demo(st), 1) as o:
            if o.plan["fonts"]:
                print("fonts missing", sid, o.plan["fonts"])
            rows.append(np.hstack([cv2.resize(over(pic, o.still(t)), None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA) for t in times]))
    return np.vstack(rows)


def main(args):
    out, ids = args[0], args[1:] or list(bank.styles())
    cv2.imwrite(out, sheet(ids)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])


if __name__ == "__main__":
    main(sys.argv[1:])
