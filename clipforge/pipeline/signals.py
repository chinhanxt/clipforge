"""Per-second moment signals and candidate windows.

Signals (index = second inside the downloaded window):
  loud  - loudness jump above the local level (screams, crowd roar, laughter)
  hype  - hype words in the transcript (mode specific)
  heat  - YouTube "most replayed" heatmap
  chat  - live-chat messages per second
  speech- words per second (podcasts need someone talking)
"""
import math
import re

import numpy as np

HYPE = {
    "gaming": r"\b(no way|oh my god|omg|what|wait|bro|let'?s go|holy|insane|crazy|yo+|wtf|dude|look at|nah|run|go go|clutch|dead|i'?m done|help)\b",
    "sports": r"\b(goal|gol+|what a|unbelievable|incredible|oh my|wow|yes+|scores?|penalty|knock(ed)? out|ko|touchdown|three|dunk|save|amazing|stunning|history)\b",
    "podcast": r"\b(honestly|the truth is|nobody|never|biggest|secret|crazy|insane|million|billion|wrong|problem|realized|mistake|actually)\b",
}

HYPE["auto"] = "|".join(HYPE[m] for m in ("gaming", "sports", "podcast"))

WEIGHTS = {  # loud, hype, heat, chat, speech
    "gaming": (1.0, 0.8, 2.0, 1.5, 0.0),
    "sports": (1.6, 0.7, 2.0, 1.0, 0.0),
    "podcast": (0.3, 0.6, 2.0, 0.8, 0.6),
    "auto": (0.8, 0.7, 2.0, 1.2, 0.3),
}


def speech_ratio(words, dur):
    """Share of seconds with someone speaking (0..1): decides how an 'auto' video is cut."""
    secs = {int(w["s"]) for w in words}
    return len(secs) / max(1.0, dur)


def loudness_db(pcm, sr=16000):
    n = len(pcm) // sr
    if n == 0:
        return np.zeros(0)
    rms = np.sqrt((pcm[: n * sr].reshape(n, sr) ** 2).mean(1) + 1e-9)
    return 20 * np.log10(rms)


def smooth(a, k):
    k = max(1, int(k))
    return np.convolve(a, np.ones(k) / k, mode="same")


def z(a):
    a = np.asarray(a, dtype=float)
    if a.size == 0 or a.std() < 1e-9:
        return np.zeros_like(a)
    return (a - np.median(a)) / (a.std() + 1e-9)


def build(mode, db, words, heatmap_raw, offset, chat):
    n = len(db)
    loud = smooth(np.clip(z(db - smooth(db, 30)), 0, None), 3)
    rx = re.compile(HYPE.get(mode, HYPE["gaming"]), re.I)
    hype = np.zeros(n)
    speech = np.zeros(n)
    for w in words:
        i = int(w["s"])
        if 0 <= i < n:
            speech[i] += 1
            if rx.search(w["w"]):
                hype[i] += 1
    hype = smooth(hype, 5)
    speech = smooth(speech, 8)
    heat = np.zeros(n)
    for h in heatmap_raw or []:
        a = int(h["start_time"] - offset)
        b = int(math.ceil(h["end_time"] - offset))
        a, b = max(0, a), min(n, b)
        if a < b:
            heat[a:b] = h["value"]
    chat = np.asarray(chat[:n] if chat else np.zeros(n), dtype=float)
    chatz = smooth(np.clip(z(smooth(chat, 10)), 0, None), 3)
    wl, wh, wheat, wchat, wsp = WEIGHTS.get(mode, WEIGHTS["gaming"])
    if not heat.any():
        wheat = 0
    if not chat.any():
        wchat = 0
    score = wl * loud + wh * z(hype).clip(0) + wheat * z(heat).clip(0) + wchat * chatz + wsp * z(speech).clip(0)
    return {"score": score, "loud": loud, "hype": hype, "heat": heat, "chat": chatz, "speech": speech,
            "has_heat": bool(wheat), "has_chat": bool(wchat)}


def pct(arr, i0, i1):
    """0..100 rank of the window's peak against the whole video."""
    if arr.size == 0 or i1 <= i0:
        return 0
    peak = float(arr[i0:i1].max())
    return int(round(100 * (arr <= peak).mean()))


def candidates(sig, words, dur, n_pick, min_len, max_len):
    """Non-overlapping windows around score peaks, snapped to word boundaries."""
    score = sig["score"]
    n = len(score)
    used = np.zeros(n, bool)
    picks = []
    for p in np.argsort(-score):
        if len(picks) >= n_pick or score[p] <= 0:
            break
        target = (min_len + max_len) / 2
        s0 = max(0.0, p - 0.6 * target)
        e0 = min(dur, s0 + target)
        ws = [x for x in words if x["s"] >= s0 and x["e"] <= e0]
        if ws:
            s0 = max(0.0, ws[0]["s"] - 0.25)
            e0 = min(dur, ws[-1]["e"] + 0.5)
        if e0 - s0 < min_len:
            e0 = min(dur, s0 + min_len)
        e0 = min(e0, s0 + max_len)
        a, b = int(s0), max(int(s0) + 1, int(e0))
        if used[a:b].any() or e0 - s0 < min(min_len, 8):
            continue
        used[a:b] = True
        picks.append({"start": round(s0, 2), "end": round(e0, 2), "peak": int(p), "signal": float(score[p])})
    picks.sort(key=lambda x: x["start"])
    return picks


def signal_breakdown(sig, s0, e0):
    a, b = int(s0), max(int(s0) + 1, int(e0))
    out = {"loud": pct(sig["loud"], a, b), "hype": pct(sig["hype"], a, b)}
    if sig["has_heat"]:
        out["heat"] = pct(sig["heat"], a, b)
    if sig["has_chat"]:
        out["chat"] = pct(sig["chat"], a, b)
    return out


def podcast_windows(sig, lines, dur, k, min_len, max_len, cuts=()):
    """Sentence-aligned windows for talk content (the model only ranks them, it never invents timestamps).

    Each window starts on a sentence, ends on a sentence that closes with . ? ! when possible,
    stays within [min_len, max_len], never crosses a chapter cut, and is scored by its strongest third
    of the per-second signal. Greedy non-overlapping best k, returned in time order.
    """
    score = sig["score"]
    n = len(score)
    target = min_len + 0.45 * (max_len - min_len)
    wins = []
    for i, first in enumerate(lines):
        ends = []                                       # (j, closes with . ? !)
        for j in range(i, len(lines)):
            s0, e0 = first["s"], lines[j]["e"]
            if e0 - s0 > max_len or any(s0 < c < e0 for c in cuts):
                break
            if e0 - s0 >= min_len:
                ends.append((j, lines[j]["text"][-1:] in ".?!"))
        if not ends:
            continue
        closing = [x for x in ends if x[1]] or ends
        best = min(closing, key=lambda x: abs(lines[x[0]]["e"] - first["s"] - target))
        j = best[0]
        s0, e0 = max(0.0, first["s"] - 0.2), min(dur, lines[j]["e"] + 0.4)
        a, b = int(s0), max(int(s0) + 1, min(n, int(math.ceil(e0))))
        seg = np.sort(score[a:b]) if b > a else np.zeros(1)
        strength = float(seg[-max(1, len(seg) // 3):].mean())
        wins.append({"start": round(s0, 2), "end": round(e0, 2), "signal": strength + (0.3 if best[1] else 0.0),
                     "text": " ".join(l["text"] for l in lines[i:j + 1])})
    picked = []
    for w in sorted(wins, key=lambda w: -w["signal"]):
        if len(picked) >= k:
            break
        if all(w["end"] <= p["start"] or w["start"] >= p["end"] for p in picked):
            picked.append(w)
    return sorted(picked, key=lambda w: w["start"])
