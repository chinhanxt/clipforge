"""Vertical 1080x1920 clip: layout, burned word-by-word captions, hook box, -14 LUFS."""
import re
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np

from ..config import FONTS
from . import facecam as fc

W, H = 1080, 1920

_SLURS = re.compile(r"\b(nigg\w*|n[i1]gg?a\w*|f[a@]gg?\w*|retard\w*|tranny\w*|chink\w*|spic\w*|kike\w*)\b", re.I)


def _mask(m):
    return m.group(0)[0] + "*" * (len(m.group(0)) - 1)


def even(n):
    return max(2, int(n) // 2 * 2)


def ts(t):
    t = max(0.0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def esc(s):
    return s.replace("\\", "").replace("{", "(").replace("}", ")").replace("\n", " ")


def wrap(text, width):
    lines, cur = [], ""
    for wd in text.split():
        if cur and len(cur) + 1 + len(wd) > width:
            lines.append(cur)
            cur = wd
        else:
            cur = (cur + " " + wd).strip()
    return lines + ([cur] if cur else [])


def caption_groups(words, s0, e0, size=3):
    """Words inside [s0, e0) grouped (max `size`, break on punctuation or pauses). Times relative to s0."""
    ws = [dict(w, w=_SLURS.sub(_mask, w["w"])) for w in words if s0 <= w["s"] < e0 and w["w"]]
    groups, cur = [], []
    for w in ws:
        if cur and (len(cur) == size or w["s"] - cur[-1]["e"] > 0.6 or cur[-1]["w"][-1:] in ".?!,"):
            groups.append(cur)
            cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    return [[{"w": x["w"], "s": x["s"] - s0, "e": x["e"] - s0} for x in g] for g in groups]


def ass_color(hex_, alpha=0.0):
    """#RRGGBB + transparency 0..1 -> ASS &HAABBGGRR."""
    h = (hex_ or "#000000").lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return "&H" + f"{int(round(alpha * 255)):02X}{b}{g}{r}".upper()


# average glyph width / font size for uppercase-ish text, per font family
GLYPH = {"Anton": 0.40, "Bangers": 0.46, "Itim": 0.50, "Paytone One": 0.60}


def _line_chars(size, font=""):
    k = next((v for f, v in GLYPH.items() if font.startswith(f)), 0.58)
    return max(8, int((W - 160) / (size * k)))


def _breaks(tokens, width):
    """Indexes after which a line break goes, so the joined tokens wrap at `width` characters."""
    out, cur = set(), 0
    for i, t in enumerate(tokens):
        if cur and cur + 1 + len(t) > width:
            out.add(i - 1)
            cur = len(t)
        else:
            cur += (1 if cur else 0) + len(t)
    return out


def _join(tokens, width, plain=None):
    plain = plain or tokens
    br = _breaks(plain, width)
    s = ""
    for i, t in enumerate(tokens):
        s += t + ("\\N" if i in br else " ")
    return s.strip()


def _style_line(name, st, align, margin_v=0, hook=False):
    box = bool(st.get("bg")) if hook else bool(st.get("box"))
    if hook:
        outline_col = ass_color(st["bg"]) if box else ass_color("#000000")
        back = outline_col if box else ass_color("#000000", 0.5)
        shadow = 0 if box else 2
    else:
        outline_col = ass_color(st.get("outline_color", "#000000"), st.get("outline_alpha", 0.0))
        back = ass_color("#000000", 0.5)
        shadow = st.get("shadow", 2)
    col = ass_color(st.get("color", "#FFFFFF"))
    return (f"Style: {name},{st['font']},{st['size']},{col},{col},{outline_col},{back},0,0,0,0,100,100,0,0,"
            f"{3 if box else 1},{st.get('outline', 6)},{shadow},{align},80,80,{margin_v},1")


HOOK_ANIM = {
    "fade": "{\\fad(0,200)}",
    "pop": "{\\fad(0,200)\\fscx118\\fscy118\\t(0,140,\\fscx100\\fscy100)}",
    "slam": "{\\fad(0,250)\\fscx165\\fscy165\\t(0,130,\\fscx100\\fscy100)}",
}


def build_ass(groups, cap_y, caption=None, hook_tpl=None, hook="", translated=None, captions=True):
    """caption / hook_tpl are template dicts from the bank (None = not drawn)."""
    styles = []
    cs = (caption or {}).get("style")
    hs = (hook_tpl or {}).get("style")
    if cs:
        styles.append(_style_line("Cap", cs, 5))
    if hs:
        styles.append(_style_line("Hook", hs, 8 if hs.get("position", "top") == "top" else 5, 150, hook=True))
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
{chr(10).join(styles)}

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    if cs and captions:
        up = (lambda x: x.upper()) if cs.get("uppercase", True) else (lambda x: x)
        width = _line_chars(cs["size"], cs["font"])
        hi = ass_color(cs.get("highlight", cs.get("color", "#FFFFFF")))
        base = ass_color(cs.get("color", "#FFFFFF"))
        pos = f"{{\\pos({W // 2},{cap_y})}}"
        pop = "{\\fscx112\\fscy112\\t(0,100,\\fscx100\\fscy100)}" if cs.get("pop") else ""
        mode = cs.get("mode", "karaoke")
        if translated is not None and mode == "karaoke":
            mode = "phrase"            # no per-word timing for translated captions
        for gi, g in enumerate(groups):
            g_end = groups[gi + 1][0]["s"] if gi + 1 < len(groups) else g[-1]["e"] + 0.4
            g_end = min(g_end, g[-1]["e"] + 0.8)
            if translated is not None:
                text = up(esc(translated[gi] if gi < len(translated) else ""))
                if text and g_end > g[0]["s"]:
                    ev.append(f"Dialogue: 0,{ts(g[0]['s'])},{ts(g_end)},Cap,,0,0,0,,{pos}{pop}{_join(text.split(), width)}")
                continue
            plain = [up(esc(x["w"])) for x in g]
            if mode == "phrase":
                if g_end > g[0]["s"]:
                    ev.append(f"Dialogue: 0,{ts(g[0]['s'])},{ts(g_end)},Cap,,0,0,0,,{pos}{pop}{_join(plain, width)}")
                continue
            for k, w in enumerate(g):
                a = w["s"]
                b = g[k + 1]["s"] if k + 1 < len(g) else g_end
                if b <= a:
                    continue
                if mode == "word":
                    toks = [plain[k]]
                    ev.append(f"Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{pos}{pop}{toks[0]}")
                    continue
                toks = [f"{{\\c{hi}&}}{t}{{\\c{base}&}}" if j == k else t for j, t in enumerate(plain)]
                ev.append(f"Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{pos}{pop if k == 0 else ''}{_join(toks, width, plain)}")
    if hs and hook:
        text = esc(hook)
        text = text.upper() if hs.get("uppercase", True) else text
        body = _join(text.split(), _line_chars(hs["size"], hs["font"]))
        where = "" if hs.get("position", "top") == "top" else f"{{\\pos({W // 2},{int(H * 0.36)})}}"
        ev.append(f"Dialogue: 1,{ts(0)},{ts(hs.get('seconds', 3.0))},Hook,,0,0,0,,{where}{HOOK_ANIM.get(hs.get('anim', 'fade'), '')}{body}")
    return hdr + "\n".join(ev) + "\n"


@lru_cache(maxsize=8)
def probe_size(video):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                          "-of", "csv=p=0", str(video)], capture_output=True, text=True, check=True).stdout.strip()
    w, h = out.split(",")[:2]
    return int(w), int(h)


def face_clusters(video, s0, e0, k=2):
    """Up to k faces that stay put across sampled frames -> [(box_px_analysis, hits)], left to right."""
    frames = fc.sample_frames(str(video), s0, e0, 12)
    if len(frames) < 4:
        return [], 0
    dets = fc.detect_faces(frames)
    out, remaining = [], [list(d) for d in dets]
    for _ in range(k):
        face, hits = fc.stable_face(remaining, len(frames))
        if face is None or hits < max(3, len(frames) * 0.4):
            break
        out.append((face, hits))
        fx, fy, fw, fh = face
        remaining = [[d for d in ds if abs((d[0] + d[2] / 2) - (fx + fw / 2)) > 1.3 * fw] for ds in remaining]
    out.sort(key=lambda f: f[0][0])
    return out, frames[0].shape[1]


def shot_crop(video, s0, e0, fps=2.0):
    """Full-height 9:16 crop that re-targets on every camera cut.

    Faces are sampled at `fps`; a cut is a big jump in the downscaled frame. Within one shot the crop
    is fixed on the median centre of the largest face (no drift, no zoom); a shot without faces keeps
    the centre. Returns (crop filter, n_shots, n_shots_with_face) or None if the video is not wider than 9:16."""
    import cv2
    sw, sh = probe_size(str(video))
    cw = even(sh * 9 / 16)
    if cw >= sw:
        return None
    cap = cv2.VideoCapture(str(video))
    det = cv2.FaceDetectorYN.create(fc.model_path(), "", (320, 320), 0.7, 0.3, 5000)
    n = max(2, int((e0 - s0) * fps) + 1)
    samples, prev = [], None
    for i in range(n):
        t = s0 + i / fps
        if t >= e0:
            break
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, f = cap.read()
        if not ok:
            continue
        small = cv2.resize(f, (960, int(960 * f.shape[0] / f.shape[1])))
        g = cv2.cvtColor(cv2.resize(small, (64, 36)), cv2.COLOR_BGR2GRAY).astype(np.float32)
        cut = prev is None or float(np.abs(g - prev).mean()) > 28
        prev = g
        det.setInputSize((small.shape[1], small.shape[0]))
        _, fs = det.detect(small)
        cx = None
        if fs is not None and len(fs):
            big = max(fs, key=lambda r: r[2] * r[3])
            if big[3] > small.shape[0] * 0.035:
                cx = (big[0] + big[2] / 2) / small.shape[1]
        samples.append((t - s0, cut, cx))
    cap.release()
    shots = []
    for t, cut, cx in samples:
        if cut or not shots:
            shots.append({"t": t, "cx": []})
        if cx is not None:
            shots[-1]["cx"].append(cx)
    # merge shots shorter than 1 s into the previous one (flashes, fades)
    merged = []
    for i, s in enumerate(shots):
        end = shots[i + 1]["t"] if i + 1 < len(shots) else e0 - s0
        if merged and end - s["t"] < 1.0:
            merged[-1]["cx"] += s["cx"]
            continue
        merged.append(s)
    xs = []
    for s in merged:
        c = float(np.median(s["cx"])) if s["cx"] else 0.5
        xs.append(min(max(0, c * sw - cw / 2), sw - cw))
    expr = f"{xs[-1]:.0f}"
    for i in range(len(merged) - 2, -1, -1):
        expr = f"if(lt(t\\,{merged[i + 1]['t']:.2f})\\,{xs[i]:.0f}\\,{expr})"
    return f"crop={cw}:{sh}:{expr}:0", len(merged), sum(1 for s in merged if s["cx"])


def tracked_crop(video, s0, e0, face, out_w, out_h, head_fill):
    track = fc.track_face(str(video), s0, e0, face)
    if not track:
        return None
    sw, sh = probe_size(str(video))
    return fc.face_crop_expr(track, sw, sh, out_w, out_h, head_fill=head_fill)


def game_offset(video, s0, e0, gw, gh, cam_box):
    """x offset of the 1080-wide game crop that avoids static overlays and the webcam (from gtavi-claudecode)."""
    import cv2
    if gw <= W:
        return 0
    cap = cv2.VideoCapture(str(video))
    frames = []
    for k in range(10):
        cap.set(cv2.CAP_PROP_POS_MSEC, (s0 + (e0 - s0) * (k + 0.5) / 10) * 1000)
        ok, f = cap.read()
        if ok:
            frames.append(cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (gw, gh)).astype(np.float32))
    cap.release()
    if len(frames) < 4:
        return (gw - W) // 2
    st = np.stack(frames)
    std, med = st.std(0), np.median(st, 0)
    edges = cv2.Canny(med.astype(np.uint8), 60, 160) > 0
    bad = (std < 6) & cv2.dilate(edges.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    x, y, w, h = cam_box
    bad[int(y * gh):int((y + h) * gh), int(x * gw):int((x + w) * gw)] = True
    cs = np.concatenate([[0], np.cumsum(bad.sum(0).astype(np.float64))])
    camcols = np.zeros(gw)
    camcols[int(x * gw):int((x + w) * gw)] = 1
    cc = np.concatenate([[0], np.cumsum(camcols)])
    best, bx = None, (gw - W) // 2
    for ox in range(0, gw - W + 1, 8):
        if cc[ox + W] - cc[ox] > 0 and cc[-1] < gw - W:
            continue
        cost = (cs[ox + W] - cs[ox]) * 0.2 + abs(ox - (gw - W) / 2) * gh * 0.05
        if best is None or cost < best:
            best, bx = cost, ox
    return bx


def visual_facts(video, windows):
    """Webcam / face counts measured on a few windows [(s, e)] of the source: {"k", "cams", "faces2", "faces1"}."""
    out = {"k": len(windows), "cams": 0, "faces2": 0, "faces1": 0}
    for s, e in windows:
        try:
            out["cams"] += fc.find_cam(str(video), s, e).get("mode") == "cam"
            n = len(face_clusters(video, s, e, 2)[0])
        except Exception:  # noqa: BLE001 - facts are a hint, never block a job
            continue
        out["faces2"] += n >= 2
        out["faces1"] += n == 1
    return out


def _engine(video, s0, e0, tpl):
    """One layout engine -> (graph, caption y) or None when the picture does not fit it."""
    sw, sh = probe_size(str(video))
    eng, prm = tpl["engine"], tpl.get("params") or {}
    if eng == "split":
        r = fc.find_cam(str(video), s0, e0)
        if r.get("mode") != "cam":
            return None
        cam_h = even(H * float(prm.get("cam_ratio", 0.40)))
        x, y, w, h = r["box"]
        gh = H - cam_h
        gw = even(sw * gh / sh) if sw * gh / sh >= W else W
        gx = even(game_offset(video, s0, e0, gw, gh, r["box"]))
        v = (f"[0:v]split[a][b];[a]crop={even(sw * w)}:{even(sh * h)}:{even(sw * x)}:{even(sh * y)},"
             f"scale={W}:{cam_h}:force_original_aspect_ratio=increase,crop={W}:{cam_h},setsar=1[cam];"
             f"[b]scale={gw}:{gh},crop={W}:{gh}:{gx}:0,setsar=1[game];[cam][game]vstack[v]")
        return v, cam_h + 40
    if eng == "speaker_split":
        faces, _ = face_clusters(video, s0, e0, 2)
        if len(faces) != 2:
            return None
        half = H // 2
        crops = [tracked_crop(video, s0, e0, f, W, half, 0.38) for f, _ in faces]
        if not all(crops):
            return None
        return (f"[0:v]split[a][b];[a]{crops[0]['filter']},scale={W}:{half},setsar=1[t];"
                f"[b]{crops[1]['filter']},scale={W}:{half},setsar=1[u];[t][u]vstack[v]"), half
    if eng == "face":
        r = shot_crop(video, s0, e0)
        if not r or not r[2]:
            return None
        return f"[0:v]{r[0]},scale={W}:{H},setsar=1[v]", 1380
    if eng == "fill":
        return f"[0:v]scale=-2:{H},crop={W}:{H},setsar=1[v]", 1380
    # fit: the source (optionally cropped to its centre) over a blurred copy or a solid colour
    cw = even(sw * min(1.0, float(prm.get("crop", 0.78))))
    fg_h = even(W * sh / cw)
    if prm.get("bg", "blur") == "blur":
        bg = f"[a]scale=-2:{H},crop={W}:{H},boxblur=28:2,eq=brightness=-0.10[bg]"
    else:
        color = {"black": "black", "white": "white"}.get(prm.get("bg"), "black")
        bg = f"[a]scale={W}:{H},drawbox=x=0:y=0:w=iw:h=ih:color={color}:t=fill[bg]"
    v = (f"[0:v]split[a][b];{bg};"
         f"[b]crop={cw}:{sh},scale={W}:{fg_h},setsar=1[fg];[bg][fg]overlay=0:(H-h)/2,setsar=1[v]")
    return v, min(H - 260, (H + fg_h) // 2 + 150)


def plan_layout(video, s0, e0, layout_tpl):
    """Try the template, then its fallback chain. -> (graph, caption y, template id used)."""
    from .. import templates
    tpl, seen = layout_tpl, set()
    while tpl and tpl["id"] not in seen:
        seen.add(tpl["id"])
        r = _engine(video, s0, e0, tpl)
        if r:
            return r[0], r[1], tpl["id"]
        tpl = templates.bank()["layout"].get(tpl.get("fallback") or "fit-blur")
    tpl = templates.bank()["layout"]["fit-blur"]
    g, y = _engine(video, s0, e0, tpl)
    return g, y, tpl["id"]


def _encoders():
    if not shutil.which("ffmpeg"):                          # `clipforge.sh doctor` says so; importing must still work
        return False
    out = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
    return "h264_nvenc" in out


HAS_NVENC = _encoders()


def render(video: Path, out: Path, s0, e0, words, layout_tpl, caption_tpl, hook_tpl, hook="", translated=None,
           captions=True, groups=None, vo=None, vo_delay=0.5):
    """Render one clip. s0/e0 are seconds in `video`. vo = narrator wav laid over the clip (original sound ducks
    under it with a slow release, no pumping). Returns (layout id used, caption groups)."""
    graph, cap_y, used = plan_layout(video, s0, e0, layout_tpl)
    groups = groups or caption_groups(words, s0, e0, size=caption_tpl["style"].get("words", 3))
    ass = out.with_suffix(".ass")
    ass.write_text(build_ass(groups, cap_y, caption_tpl, hook_tpl, hook, translated, captions), encoding="utf-8")
    sub = str(ass).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    fdir = str(FONTS).replace(":", "\\:")
    graph += f";[v]fps=30,subtitles='{sub}':fontsdir='{fdir}'[vo]"
    venc = (["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "21", "-b:v", "0"] if HAS_NVENC
            else ["-c:v", "libx264", "-preset", "medium", "-crf", "20"])
    loud = "loudnorm=I=-14:TP=-1.5:LRA=11"
    if vo:
        ms = int(vo_delay * 1000)
        graph += (f";[0:a]aresample=48000[orig];[1:a]aresample=48000,adelay={ms}:all=1,apad,asplit=2[vk][vm]"
                  f";[orig][vk]sidechaincompress=threshold=0.02:ratio=12:attack=150:release=1400[duck]"
                  f";[duck][vm]amix=inputs=2:duration=first:normalize=0,{loud}[aout]")
        audio = ["-i", str(vo), "-filter_complex", graph, "-map", "[vo]", "-map", "[aout]"]
    else:
        audio = ["-filter_complex", graph, "-map", "[vo]", "-map", "0:a?", "-af", loud]
    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", f"{s0:.2f}", "-to", f"{e0:.2f}", "-i", str(video), *audio,
           *venc, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
           "-movflags", "+faststart", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 and HAS_NVENC:   # NVENC busy or unavailable: software encode
        i = cmd.index("h264_nvenc") - 1
        cmd[i:i + 10] = ["-c:v", "libx264", "-preset", "medium", "-crf", "20"]
        r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-600:])
    thumb = out.with_suffix(".jpg")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "1.2", "-i", str(out), "-frames:v", "1",
                    "-vf", "scale=360:-2", "-q:v", "4", str(thumb)], check=False)
    return used, groups
