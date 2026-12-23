#!/usr/bin/env bash
# Start ClipForge at http://127.0.0.1:7860
cd "$(dirname "$0")"
# faster-whisper needs cuBLAS/cuDNN from the nvidia-* pip wheels to run on the GPU
NV=$(.venv/bin/python - <<'PY'
import importlib.util, os
dirs = []
for p in ("nvidia.cublas", "nvidia.cudnn", "nvidia.cuda_runtime"):
    s = importlib.util.find_spec(p)
    for d in (s.submodule_search_locations if s else []):
        if os.path.isdir(os.path.join(d, "lib")):
            dirs.append(os.path.join(d, "lib"))
print(":".join(dirs))
PY
)
export LD_LIBRARY_PATH="${NV}${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
exec .venv/bin/python -m uvicorn clipforge.app:app --host "${CLIPFORGE_HOST:-127.0.0.1}" --port "${CLIPFORGE_PORT:-7860}"
