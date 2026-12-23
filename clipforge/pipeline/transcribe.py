"""Word-level transcript with faster-whisper (GPU when available)."""
import json
import logging
import subprocess
import wave
from pathlib import Path

import numpy as np

from ..config import WHISPER_MODEL

log = logging.getLogger("clipforge.transcribe")


def extract_audio(video: Path, wav: Path):
    if not wav.exists():
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-ac", "1", "-ar", "16000", str(wav)], check=True)
    return wav


def read_pcm(wav: Path):
    with wave.open(str(wav)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768


def transcribe(wav: Path, out: Path, language=None, progress=None):
    """-> [{"w","s","e"}] and the detected language. Cached in out."""
    if out.exists():
        d = json.loads(out.read_text(encoding="utf-8"))
        return d["words"], d["language"]
    from faster_whisper import WhisperModel
    pcm = read_pcm(wav)
    total = len(pcm) / 16000 or 1

    def run_on(device):
        model = WhisperModel(WHISPER_MODEL, device=device, compute_type="float16" if device == "cuda" else "int8")
        segs, info = model.transcribe(pcm, language=language or None, word_timestamps=True, vad_filter=True)
        words = []
        for s in segs:
            for w in s.words or []:
                if w.word.strip():
                    words.append({"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)})
            if progress:
                progress(min(1.0, s.end / total))
        return words, info.language

    try:
        import ctranslate2
        cuda = ctranslate2.get_cuda_device_count() > 0
    except Exception:
        cuda = False
    try:
        words, lang = run_on("cuda" if cuda else "cpu")
    except RuntimeError as e:
        log.warning("whisper on GPU failed (%s), using CPU - start the app with run.sh", e)
        words, lang = run_on("cpu")
    out.write_text(json.dumps({"words": words, "language": lang}, ensure_ascii=False), encoding="utf-8")
    return words, lang


def sentences(words, max_gap=0.8, max_len=28):
    """Group words into sentence-like lines: [{"s","e","text"}]."""
    out, cur = [], []
    for w in words:
        if cur and (w["s"] - cur[-1]["e"] > max_gap or len(cur) >= max_len):
            out.append(cur)
            cur = []
        cur.append(w)
        if w["w"][-1:] in ".?!":
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return [{"s": g[0]["s"], "e": g[-1]["e"], "text": " ".join(x["w"] for x in g)} for g in out]
