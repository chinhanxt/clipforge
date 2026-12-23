"""comp.json + src.mp4 -> the finished MP4. Footage from ffmpeg, graphics from Chrome, joined in numpy, encoded once."""
import json
import subprocess
import threading
import wave
from pathlib import Path

import cv2
import numpy as np

from . import picture, scene, sfx
from .stage import Overlay

SR = sfx.SR


class ExportError(RuntimeError):
    pass


def _nvenc(cache=[]):  # noqa: B006
    if not cache:
        r = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=256x256:d=0.1", "-c:v", "h264_nvenc", "-f", "null", "-"], capture_output=True)
        cache.append(r.returncode == 0)
    return cache[0]


def _pcm(path, ch=2):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a:0", "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, ch).copy() if r.returncode == 0 else np.zeros((0, ch), np.float32)


def _duck(voice, depth, n):
    """Gain curve that dips under a voice: quick down, slow back up, so nothing pumps."""
    hop = SR // 50
    v = voice[:len(voice) // hop * hop].reshape(-1, hop)
    level = np.sqrt((v ** 2).mean(1)) if len(v) else np.zeros(1)
    g, out = 1.0, np.empty(len(level))
    for i, x in enumerate(level):
        want = depth if x > .012 else 1.0
        g += (want - g) * (.16 if want < g else .014)
        out[i] = g
    return np.interp(np.arange(n), np.arange(len(out)) * hop, out, right=1.0).astype(np.float32)[:, None]


def mix(comp, src: Path, out: Path):
    """Sound of the clip: kept pieces with 12 ms fades at every cut, narration, music, sound effects."""
    n = int(comp["dur"] * SR)
    whole, parts, f = _pcm(src), [], int(.012 * SR)
    ramp = np.linspace(0, 1, f, dtype=np.float32)[:, None]
    for a, b in comp["picture"]["segs"]:
        p = whole[int(a * SR):int(b * SR)].copy()
        want = int(round((b - a) * SR))
        p = np.pad(p, ((0, max(0, want - len(p))), (0, 0)))[:want]
        if len(p) > 2 * f:
            p[:f] *= ramp
            p[-f:] *= ramp[::-1]
        parts.append(p)
    y = np.concatenate(parts) if parts else np.zeros((n, 2), np.float32)
    y = np.pad(y, ((0, max(0, n - len(y))), (0, 0)))[:n]
    s = comp["sound"]
    if s.get("vo") and Path(s["vo"]["file"]).exists():
        v = _pcm(s["vo"]["file"], 1)[:, 0]
        lay = np.zeros(n, np.float32)
        a = int(s["vo"].get("at", .5) * SR)
        lay[a:a + len(v)] = v[:max(0, n - a)]
        y = y * _duck(lay, .22, n) + lay[:, None]
    if s.get("music") and Path(s["music"]["file"]).exists():
        m = _pcm(s["music"]["file"])
        if len(m):
            m = np.tile(m, (n // len(m) + 1, 1))[:n] * 10 ** (s["music"].get("gain", -20) / 20)
            m[-SR:] *= np.linspace(1, 0, SR, dtype=np.float32)[:, None]
            y = y + m * _duck(y.mean(1), .6, n)
    rms = np.sqrt((y ** 2).mean()) + 1e-6                      # cues sit at a fixed distance from how loud the clip is
    level = float(np.clip(20 * np.log10(rms) + 18, -24, 0))
    y = y + sfx.bed(s["cues"], comp["dur"], s["gain"] + 9 + level * .8)[:n, None]
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(y / max(1, np.abs(y).max()), -1, 1) * 32767).astype("<i2").tobytes())
    return out


def _reader(src, flt, w, h, ch, dec=()):
    p = subprocess.Popen(["ffmpeg", "-v", "error", *dec, "-i", str(src), "-filter_complex", flt, "-map", "[pic]", "-f", "rawvideo",
                          "-pix_fmt", "rgb24" if ch == 3 else "gray", "-"], stdout=subprocess.PIPE, bufsize=1 << 24)
    last = np.zeros((h, w, 3) if ch == 3 else (h, w), np.uint8)
    size = last.size
    try:
        while True:
            b = p.stdout.read(size)
            if len(b) == size:
                last = np.frombuffer(b, np.uint8).reshape(last.shape)
            yield last                                          # past the end: hold the last picture
    finally:
        p.kill()
        p.wait()


class _Layer:
    """One graphics layer, kept premultiplied so that laying it over a frame is two SIMD calls."""

    def __init__(self, ov, w, h):
        self.it, self.ov = ov.frames(), ov
        self.rgb, self.inv = np.zeros((h, w, 3), np.uint8), np.full((h, w, 3), 255, np.uint8)

    def next(self):
        cur = next(self.it)
        for x, y, w, h in self.ov.changed:
            c = cur[y:y + h, x:x + w]
            a = cv2.merge([c[..., 3]] * 3)
            self.rgb[y:y + h, x:x + w] = cv2.multiply(c[..., :3].copy(), a, scale=1 / 255)
            self.inv[y:y + h, x:x + w] = 255 - a

    def over(self, img):
        return cv2.add(cv2.multiply(img, self.inv, scale=1 / 255), self.rgb)


def frames(comp, src, matte=None):
    """Finished RGB frames of the clip."""
    w, h, fps, pic = comp["w"], comp["h"], comp["fps"], comp["picture"]
    n, sc = max(1, round(comp["dur"] * fps)), pic["scenes"]
    use = matte and Path(matte).exists() and pic["matte"]
    look = (pic.get("look") or {}).get("ff")
    video = _reader(src, picture.graph(pic, look, fps), w, h, 3)
    mask = None
    if use:
        cap = cv2.VideoCapture(str(matte))
        size = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        cap.release()
        mask = _reader(matte, picture.graph(pic, None, fps, size), w, h, 1)
    back = Overlay({**comp, "items": comp["back"]}, pages=2) if comp["back"] else None
    try:
        front = Overlay(comp, pages=2 if back else 4)
        try:
            top, low = _Layer(front, w, h), _Layer(back, w, h) if back else None
            hold = None
            for i in range(n):
                t = i / fps
                img = next(video)
                m = next(mask) if mask else None
                if scene.frozen(sc, t) != t:
                    hold = hold if hold is not None else (img.copy(), m.copy() if m is not None else None)
                    img, m = hold
                else:
                    hold = None
                img, m = scene.draw(img, m, sc, t)
                if low:
                    low.next()
                    if any(q["at"] <= t < q["at"] + q["dur"] for q in comp["back"]):
                        img = scene.mix(low.over(img), img, m) if m is not None else low.over(img)
                top.next()
                yield top.over(img)
        finally:
            front.close()
    finally:
        if back:
            back.close()
        video.close()
        if mask:
            mask.close()


def export(comp, src: Path, out: Path, matte=None, progress=None):
    w, h, fps = comp["w"], comp["h"], comp["fps"]
    n = max(1, round(comp["dur"] * fps))
    wav, tmp, err = out.with_suffix(".mix.wav"), out.with_suffix(".part.mp4"), []
    sound = threading.Thread(target=lambda: _try(lambda: mix(comp, src, wav), err))
    sound.start()
    venc = ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "21", "-b:v", "0", "-maxrate", "16M", "-bufsize", "24M"] if _nvenc() else ["-c:v", "libx264", "-preset", "fast", "-crf", "19"]
    sound.join()
    if err:
        raise err[0]
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-i", str(wav),
                            "-map", "0:v", "-map", "1:a", *venc, "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(tmp)],
                           stdin=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=1 << 24)
    thumb, at = out.with_suffix(".jpg"), min(n - 1, round(1.1 * fps))
    try:
        for i, f in enumerate(frames(comp, src, matte)):
            enc.stdin.write(f)
            if i == at:
                cv2.imwrite(str(thumb), cv2.cvtColor(cv2.resize(f, (540, 960), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])
            if progress and i % 15 == 0:
                progress(i / n)
        enc.stdin.close()
        msg = enc.stderr.read().decode(errors="replace")
        if enc.wait():
            raise ExportError(msg[-400:])
        tmp.replace(out)
    except BrokenPipeError:
        raise ExportError(enc.stderr.read().decode(errors="replace")[-400:]) from None
    finally:
        if enc.poll() is None:
            enc.kill()
        wav.unlink(missing_ok=True)
        tmp.unlink(missing_ok=True)
    return out


def _try(fn, err):
    try:
        fn()
    except Exception as e:  # noqa: BLE001 - handed to the caller's thread
        err.append(e)


def stills(comp, src, times, matte=None):
    """Finished frames at a few moments (RGB), without rendering the clip: for checks and thumbnails."""
    out = []
    with Overlay(comp, pages=1) as front:
        back = Overlay({**comp, "items": comp["back"]}, pages=1) if comp["back"] else None
        try:
            for t in times:
                out.append(_one(comp, src, matte, t, front, back))
        finally:
            if back:
                back.close()
    return out


def _one(comp, src, matte, t, front, back):
    pic, w, h = comp["picture"], comp["w"], comp["h"]
    tt = scene.frozen(pic["scenes"], t)
    a0, file_t = 0.0, pic["segs"][-1][1] - .05
    for a, b in pic["segs"]:
        if tt < a0 + b - a:
            file_t = a + tt - a0
            break
        a0 += b - a
    def grab(path, ch, size=None):
        panes = [{**p, "keys": [[0, *_key(p, tt)]]} for p in pic["panes"]]
        one = {**pic, "segs": [[0, 1]], "panes": panes}
        g = picture.graph(one, (pic.get("look") or {}).get("ff") if ch == 3 else None, 30, size)
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, file_t):.3f}", "-t", "1", "-i", str(path), "-filter_complex", g, "-map", "[pic]", "-frames:v", "1", "-f", "rawvideo",
                            "-pix_fmt", "rgb24" if ch == 3 else "gray", "-"], capture_output=True)
        a = np.frombuffer(r.stdout, np.uint8)
        return a.reshape((h, w, 3) if ch == 3 else (h, w)).copy() if len(a) else np.zeros((h, w, 3) if ch == 3 else (h, w), np.uint8)
    img, m = grab(src, 3), None
    if matte and Path(matte).exists() and pic["matte"]:
        c = cv2.VideoCapture(str(matte))
        size = int(c.get(3)), int(c.get(4))
        c.release()
        m = grab(matte, 1, size)
    img, m = scene.draw(img, m, pic["scenes"], t)

    def over(im, ov):
        a = ov.still(t)
        k = cv2.merge([a[..., 3]] * 3)
        return cv2.add(cv2.multiply(im, 255 - k, scale=1 / 255), cv2.multiply(a[..., :3].copy(), k, scale=1 / 255))
    if back:
        img = scene.mix(over(img, back), img, m) if m is not None else over(img, back)
    return over(img, front)


def _key(p, t):
    ks = p["keys"]
    i = max([j for j, k in enumerate(ks) if k[0] <= t + 1e-3] or [0])
    if not p["ease"] or i + 1 >= len(ks):
        return ks[i][1:]
    a, b = ks[i], ks[i + 1]
    f = min(1, max(0, (t - a[0]) / max(1e-3, b[0] - a[0])))
    return [a[1] + f * (b[1] - a[1]), a[2] + f * (b[2] - a[2])]


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
