"""Cut the people out of the footage: matte.mp4, a grey video with the same timing and shape as the source.

MODNet (Apache-2.0). On an NVIDIA card it runs through torch (about 40 ms a frame), otherwise through onnxruntime on
the CPU at 10 frames a second. Only made for clips that use an effect behind the speaker.
"""
import json
import subprocess
import threading
import urllib.request
from pathlib import Path

import numpy as np

from ..config import ROOT

URL = "https://huggingface.co/Xenova/modnet/resolve/main/onnx/model.onnx"
MODEL = ROOT / "assets" / "models" / "modnet.onnx"
SIDE = 512
_lock = threading.Lock()
_net = None


def _file():
    if not MODEL.exists() or MODEL.stat().st_size < 20_000_000:
        MODEL.parent.mkdir(parents=True, exist_ok=True)
        tmp = MODEL.with_suffix(".part")
        urllib.request.urlretrieve(URL, tmp)
        tmp.replace(MODEL)
    return str(MODEL)


def _gpu():
    import warnings

    import torch
    if not torch.cuda.is_available():
        return None
    import onnx2torch
    import onnx2torch.node_converters.batch_norm as bn

    class Ranks(dict):                                    # the model file does not say its batch norms are 2-D
        def __missing__(self, _):
            return self[2]
    bn._BN_CLASS_FROM_SPATIAL_RANK = Ranks(bn._BN_CLASS_FROM_SPATIAL_RANK)
    warnings.filterwarnings("ignore", module="onnx2torch")
    net = onnx2torch.convert(_file()).eval().half().cuda()

    def run(batch):
        with torch.inference_mode():
            x = torch.from_numpy(batch.copy()).cuda().permute(0, 3, 1, 2).half() / 127.5 - 1
            return np.concatenate([(net(x[i:i + 1])[:, 0].float() * 255).byte().cpu().numpy() for i in range(len(x))])
    return run, 30


def _cpu():
    import onnxruntime as ort
    s = ort.InferenceSession(_file(), providers=["CPUExecutionProvider"])
    name = s.get_inputs()[0].name

    def run(batch):
        x = batch.astype(np.float32).transpose(0, 3, 1, 2) / 127.5 - 1
        return np.concatenate([(s.run(None, {name: x[i:i + 1]})[0][:, 0] * 255).astype(np.uint8) for i in range(len(x))])
    return run, 10


def _load():
    global _net
    if _net is None:
        try:
            _net = _gpu()
        except Exception:  # noqa: BLE001 - no torch, no card, no memory: the CPU does it
            _net = None
        _net = _net or _cpu()
    return _net


def make(video: Path, out: Path, w, h, spans, progress=None):
    """Grey cut-out video for the seconds in spans [[from, to]] (black elsewhere). Grows when later edits need more."""
    note, have = out.with_suffix(".json"), []
    if out.exists() and note.exists():
        have = json.loads(note.read_text())
        if all(any(a <= x + .05 and b >= y - .05 for a, b in have) for x, y in spans):
            return out
    need = []
    for a, b in sorted([max(0, a - .3), b + .3] for a, b in [*have, *spans]):
        if need and a <= need[-1][1] + .5:
            need[-1][1] = max(need[-1][1], b)
        else:
            need.append([a, b])
    with _lock:
        run, fps = _load()
        W = H = SIDE                                           # squashed to a square: wider input leaves holes in faces
        shape = f"{round(w * SIDE / h / 32) * 32}:{SIDE}" if w >= h else f"{SIDE}:{round(h * SIDE / w / 32) * 32}"
        tmp, size, total, n = out.with_suffix(".part.mp4"), W * H * 3, sum(b - a for a, b in need), 0
        dst = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                                "-vf", f"fps=30,scale={shape}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-g", "15", "-pix_fmt", "yuv420p", str(tmp)], stdin=subprocess.PIPE)
        black, at = bytes(W * H), 0                            # at = frames written so far
        for a, b in need:
            while at < round(a * fps):
                dst.stdin.write(black)
                at += 1
            src = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{at / fps:.3f}", "-t", f"{b - at / fps:.3f}", "-i", str(video), "-vf", f"fps={fps},scale={W}:{H}:flags=area",
                                    "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, bufsize=1 << 24)
            prev = None
            while buf := src.stdout.read(size * 4):
                batch = np.frombuffer(buf, np.uint8)
                batch = batch[:len(batch) // size * size].reshape(-1, H, W, 3)
                if not len(batch):
                    break
                for f, m in zip(batch, run(batch)):
                    m, small = m.astype(np.float32), f[::16, ::16].astype(np.float32)
                    if prev is not None and np.abs(small - prev[1]).mean() < 26:   # calm the edges, never across a cut
                        m = .7 * m + .3 * prev[0]
                    prev = (m, small)
                    dst.stdin.write(np.clip((m - 128) * 1.25 + 128, 0, 255).astype(np.uint8).tobytes())
                    at += 1
                    n += 1
                if progress:
                    progress(min(1, n / fps / total))
            src.wait()
        dst.stdin.close()
        if dst.wait() or not n:
            raise RuntimeError("Không tách được người khỏi nền")
        tmp.replace(out)
        note.write_text(json.dumps([[round(a, 2), round(b, 2)] for a, b in need]))
    return out


def unload():
    """Give the video memory back (transcription and the encoder need it)."""
    global _net
    if _net:
        _net = None
        try:
            import gc

            import torch
            gc.collect()
            torch.cuda.empty_cache()
        except ImportError:
            pass
