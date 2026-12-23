"""Voice-over for clips that have (almost) nobody talking: gameplay, action, scenery.

The LLM writes the lines (prompts/voiceover.md); ~/video-studio/bin/voice_engine.py reads them with the
owner's chosen voice (VOICES[lang], OmniVoice). Runs in the studio's own Python (its torch / OmniVoice install),
one process per job so the model loads once. Clips that already have someone talking keep their own audio.
"""
import json
import subprocess
from pathlib import Path

from ..config import VOICE_BIN, VOICE_PY, VOICES

DELAY = 0.5          # seconds of original sound before the narrator starts
WPS = 2.5            # narrator words per second (OmniVoice, English, normal pace)


def speech_share(words, s0, e0):
    """Share of the clip's seconds that already have speech."""
    secs = {int(w["s"]) for w in words if s0 <= w["s"] < e0}
    return len(secs) / max(1.0, e0 - s0)


def wants_voiceover(words, s0, e0):
    return speech_share(words, s0, e0) < 0.3


def target_words(dur):
    """Fill about 80% of the clip so the payoff moment can breathe."""
    return max(8, int((dur - DELAY - 1.5) * WPS * 0.8))


_SCRIPT = r"""
import json, sys
import numpy as np, soundfile as sf
sys.path.insert(0, ".")
import voice_engine as ve
jobs = json.loads(sys.stdin.read())
E = ve.Engines()
out = []
for j in jobs:
    a = E.synth(j["voice"], j["text"])
    if len(a) / ve.SR > j["max_s"]:
        a = E.synth(j["voice"], j["text"], duration=j["max_s"])
    sf.write(j["out"], a, ve.SR)
    out.append({"out": j["out"], "seconds": round(len(a) / ve.SR, 2)})
E.close()
print("RESULT " + json.dumps(out))
"""


def synth_many(items, lang="en", timeout=1800):
    """items: [{"text", "out": Path, "max_s": float}] -> {out path: seconds}. One model load for the batch."""
    voice = VOICES.get(lang)
    if not voice:
        raise RuntimeError(f"Chưa có giọng lồng tiếng cho ngôn ngữ '{lang}'")
    jobs = [{"voice": voice, "text": it["text"], "out": str(it["out"]), "max_s": float(it["max_s"])} for it in items]
    r = subprocess.run([VOICE_PY, "-c", _SCRIPT], input=json.dumps(jobs), cwd=VOICE_BIN, capture_output=True,
                       text=True, timeout=timeout)
    line = next((l for l in r.stdout.splitlines() if l.startswith("RESULT ")), None)
    if r.returncode != 0 or not line:
        raise RuntimeError(f"Lồng tiếng lỗi: {(r.stderr or r.stdout)[-400:]}")
    return {x["out"]: x["seconds"] for x in json.loads(line[7:])}


def words_of(vo_wav: Path, s0, lang="en"):
    """Word timings of the voice-over, shifted onto the source timeline (captions follow the narrator)."""
    from . import transcribe
    pcm16 = vo_wav.with_suffix(".16k.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(vo_wav), "-ac", "1", "-ar", "16000", str(pcm16)], check=True)
    words, _ = transcribe.transcribe(pcm16, vo_wav.with_suffix(".words.json"), lang)
    pcm16.unlink(missing_ok=True)
    return [{"w": w["w"], "s": round(w["s"] + s0 + DELAY, 2), "e": round(w["e"] + s0 + DELAY, 2)} for w in words]
