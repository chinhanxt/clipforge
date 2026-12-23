import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("CLIPFORGE_DATA", ROOT / "data"))
if (DATA / "env").exists():                                  # this machine's own settings, one CLIPFORGE_X=value per line
    for _line in (DATA / "env").read_text(encoding="utf-8").splitlines():
        if "=" in _line and not _line.startswith("#"):
            os.environ.setdefault(*(x.strip() for x in _line.split("=", 1)))
JOBS = DATA / "jobs"
SECRETS = DATA / "secrets"
DB_PATH = DATA / "clipforge.db"
FONTS = ROOT / "assets" / "fonts"
WEB = ROOT / "web"

WHISPER_MODEL = os.environ.get("CLIPFORGE_WHISPER", "large-v3-turbo")
CLAUDE_BIN = os.environ.get("CLIPFORGE_CLAUDE", "claude")
CLAUDE_MODEL = os.environ.get("CLIPFORGE_CLAUDE_MODEL", "sonnet")
LLM = os.environ.get("CLIPFORGE_LLM", "claude")            # claude | agy
AGY_BIN = os.environ.get("CLIPFORGE_AGY", "agy")                 # plain agy; ClipForge supplies the account
AGY_SWITCHER = Path(os.environ.get("CLIPFORGE_AGY_SWITCHER", Path.home() / "tool-app/antigravity-switcher"))
AGY_PROXY_PORT = int(os.environ.get("CLIPFORGE_AGY_PORT", "8897"))
SETTINGS = DATA / "settings.json"
AGY_MODEL = os.environ.get("CLIPFORGE_AGY_MODEL", "")     # empty = agy default model
AGY_TOOLS = Path(os.environ.get("CLIPFORGE_AGY_TOOLS", Path.home() / "video-studio/youtube_AI/bin"))  # agy_cleanup.py
PROMPTS = ROOT / "clipforge" / "prompts"
# YouTube posting is handed to Muse (muse.ai), which manages the channels from its cloud browser
MUSE2API_SRC = Path(os.environ.get("CLIPFORGE_MUSE2API", Path.home() / "projects/muse2api/src"))
MUSE_THREAD = os.environ.get("CLIPFORGE_MUSE_THREAD", "")
# Voice-over: ~/video-studio's voice engine (OmniVoice clone chosen by the owner 2026-12-16). English only for now;
# a Vietnamese voice is the owner's call (clone or a ready voice), so ClipForge never narrates Vietnamese by itself.
VOICE_BIN = Path(os.environ.get("CLIPFORGE_VOICE_BIN", Path.home() / "video-studio/bin"))
VOICE_PY = os.environ.get("CLIPFORGE_VOICE_PY", "/usr/bin/python3")
VOICES = {"en": os.environ.get("CLIPFORGE_VOICE_EN", "English Narrator")}
# The only YouTube channels ClipForge may post to (@a,@b). Empty = none; the owner's other channels are never touched.
MUSE_CHANNELS = [h for h in os.environ.get("CLIPFORGE_MUSE_CHANNELS", "").split(",") if h]
MAX_WINDOW = 3600          # seconds of source processed per job
HOST = os.environ.get("CLIPFORGE_HOST", "127.0.0.1")
PORT = int(os.environ.get("CLIPFORGE_PORT", "7860"))

MIN_RENDER_SCORE = int(os.environ.get("CLIPFORGE_MIN_SCORE", "80"))   # clips below this are not rendered (best 2 always kept)

LENGTHS = {               # preferred clip length -> (min, max) seconds
    "under30": (12, 30),
    "30to60": (28, 60),
    "60to90": (55, 90),
    "90to180": (85, 180),
}

for p in (JOBS, SECRETS):
    p.mkdir(parents=True, exist_ok=True)
