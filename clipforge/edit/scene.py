"""What happens to the picture itself while an effect plays: camera, room behind the speaker, grade, freeze.

A block may carry "scene" in its block.json: {"keys": {"zoom": [[0,1],[.2,1.4],[-.3,1.4],[-0.0,1]]}, "special": "dots"}.
Times are seconds from the start of the effect, negative ones count from its end. values(scene, t) gives the numbers at a
moment; engine/picture.js draws the same numbers in the browser, so what you see is what is exported.
"""
import cv2
import numpy as np

BASE = {"zoom": 1.0, "head_at": 0.0, "look_x": 0.0, "dim": 0.0, "blur": 0.0, "mix": 0.0, "sat": 1.0, "psat": 1.0, "pdim": 0.0,
        "x": 0.0, "y": 0.0, "scale": 1.0, "radius": 0.0, "grade": 0.0, "vig": 0.0, "k": 0.0}
GRADES = {                                              # rgb gain, rgb lift, saturation, contrast
    "moody": ([.92, .95, .96], [-.02, .005, .03], .62, 1.12), "bw": ([1, 1, 1], [0, 0, 0], 0, 1.25),
    "warm": ([1.08, 1.0, .86], [.02, .01, 0], 1.05, 1.03), "cool": ([.9, 1.0, 1.1], [0, 0, .01], 1, 1.03),
    "pop": ([1, 1, 1], [0, 0, 0], 1.35, 1.12), "red": ([1.05, .22, .22], [.05, 0, .0], .1, 1.15),
}


def resolve(keys, dur):
    """Times counted from the end (negative, or -0.0) become seconds from the start; order is kept on short effects."""
    out, last = [], 0.0
    for a, v in keys:
        a = dur + a if a < 0 or str(a) == "-0.0" else a
        last = max(last, min(dur, a))
        out.append([round(last, 3), v])
    return out


def _at(ks, t):
    if t <= ks[0][0]:
        return ks[0][1]
    for (a, v), (b, u) in zip(ks, ks[1:]):
        if t < b:
            k = (t - a) / max(1e-6, b - a)
            return v + (u - v) * (k * k * (3 - 2 * k))
    return ks[-1][1]


def values(scenes, t):
    """The picture's numbers at time t: later effects win over earlier ones."""
    v, extra = dict(BASE), {}
    for s in scenes:
        l = t - s["at"]
        if not 0 <= l < s["dur"]:
            continue
        for k, keys in s.get("keys", {}).items():
            v[k] = _at(keys, l)
        extra.update({k: s[k] for k in ("special", "color", "tone", "head", "seed") if k in s}, t=l, dur=s["dur"])
    return v, extra


def _hex(c):
    c = (c or "#000000").lstrip("#")
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def _sat(img, s):
    if abs(s - 1) < .004:
        return img
    g = cv2.cvtColor(cv2.cvtColor(img, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB)
    return cv2.addWeighted(img, s, g, 1 - s, 0)


_luts = {}


def grade(img, tone, k):
    if k < .004:
        return img
    gain, lift, sat, con = GRADES.get(tone, GRADES["moody"])
    if tone not in _luts:
        x = np.arange(256, dtype=np.float32) / 255
        _luts[tone] = np.stack([np.clip(((x - .5) * con + .5) * g + a, 0, 1) for g, a in zip(gain, lift)], -1)[None] * 255
    out = cv2.LUT(_sat(img, sat), _luts[tone].astype(np.uint8))
    return out if k > .996 else cv2.addWeighted(out, k, img, 1 - k, 0)


def mix(a, b, m):
    """a where m is 0, b where m is 1 (m = H x W uint8)."""
    m3 = cv2.merge([m, m, m])
    return cv2.add(cv2.multiply(a, cv2.bitwise_not(m3), scale=1 / 255), cv2.multiply(b, m3, scale=1 / 255))


def _vignette(img, k, cache={}):  # noqa: B006
    h, w = img.shape[:2]
    if (h, w) not in cache:
        y, x = np.ogrid[0:h, 0:w]
        cache[(h, w)] = np.clip(((x - w / 2) / (w * .75)) ** 2 + ((y - h / 2) / (h * .7)) ** 2, 0, 1).astype(np.float32)
    v = ((1 - k * cache[(h, w)]) * 255).astype(np.uint8)
    return cv2.multiply(img, cv2.merge([v, v, v]), scale=1 / 255)


def _warp(img, M, border=cv2.BORDER_REFLECT, flags=cv2.INTER_LINEAR):
    return cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), flags=flags, borderMode=border)


def _special(img, name, e, v):
    h, w = img.shape[:2]
    k = v["k"]
    if name == "dots" and k < .999:                         # picture built from glowing dots, then in focus
        cell = 18
        small = cv2.resize(img, (w // cell, h // cell), interpolation=cv2.INTER_AREA)
        lum = cv2.cvtColor(small, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
        rnd = np.random.default_rng(7).random(lum.shape, np.float32)
        on = np.clip((k * 1.7 - rnd) * 3, 0, 1)
        r = np.repeat(np.repeat(np.sqrt(lum) * on * cell * .62, cell, 0), cell, 1)
        r = cv2.copyMakeBorder(r, 0, h - r.shape[0], 0, w - r.shape[1], cv2.BORDER_REPLICATE)
        y, x = np.ogrid[0:h, 0:w]
        d = np.sqrt((x % cell - cell / 2) ** 2 + (y % cell - cell / 2) ** 2)
        a = (np.clip(r - d + .5, 0, 1) * 255).astype(np.uint8)
        dot = cv2.multiply(np.full_like(img, 255), tuple(float(c) for c in _hex(e.get("color") or "#FF8A3D")) + (0.0,), scale=1 / 255)
        out = mix(np.full_like(img, 8), dot, a)
        f = max(0, (k - .72) / .28)
        return cv2.addWeighted(img, f, out, 1 - f, 0) if f else out
    if name == "swipe":                                     # graded on the left of a slanted moving line
        x = int(w * (k * 1.3 - .15))
        m = np.zeros((h, w), np.uint8)
        cv2.fillPoly(m, [np.array([[0, 0], [x + 90, 0], [x - 90, h], [0, h]])], 255, cv2.LINE_AA)
        out = mix(img, grade(img, e.get("tone") or "moody", 1), m)
        cv2.line(out, (x + 90, 0), (x - 90, h), (255, 255, 255), 6, cv2.LINE_AA)
        return out
    if name == "tunnel" and k > .01:                        # the frame inside itself, turning
        out = img
        for i in range(1, 6):
            s = (1 - .2 * i * k) + .2 * ((e["t"] * .8) % 1) * k * .5
            if s <= .1 or s >= 1:
                continue
            M = cv2.getRotationMatrix2D((w / 2, h / 2), (6 * i * k * np.sin(e["t"] * 1.2)), s)
            layer = _warp(img, M, cv2.BORDER_CONSTANT)
            m = _warp(np.full((h, w), 255, np.uint8), M, cv2.BORDER_CONSTANT)
            edge = cv2.subtract(m, _warp(np.full((h, w), 255, np.uint8), cv2.getRotationMatrix2D((w / 2, h / 2), (6 * i * k * np.sin(e["t"] * 1.2)), s * .988), cv2.BORDER_CONSTANT))
            out = mix(out, layer, m)
            out = mix(out, np.full_like(img, 235), edge)
        return out
    return img


def draw(img, matte, scenes, t):
    """Picture (RGB) and matte (grey or None) at time t -> (picture, matte) after the active effects."""
    v, e = values(scenes, t)
    if not e:
        return img, matte
    h, w = img.shape[:2]
    head = e.get("head") or [w / 2, h * .38, w * .3]
    if v["zoom"] > 1.002:
        z = min(v["zoom"], 2)
        cx, cy = head[0] + v["look_x"] * w / z, head[1] + v["head_at"] * h / z
        x0, y0 = np.clip(cx - w / z / 2, 0, w - w / z), np.clip(cy - h / z / 2, 0, h - h / z)
        M = np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]])
        img, matte = _warp(img, M, flags=cv2.INTER_CUBIC), _warp(matte, M) if matte is not None else None
    img = grade(img, e.get("tone"), v["grade"])
    room, person = _sat(img, v["sat"]), _sat(img, v["psat"])
    if v["blur"] > .5:
        s = cv2.resize(room, (w // 4, h // 4), interpolation=cv2.INTER_AREA).astype(np.float32)
        if matte is not None:                                  # blur the room alone, or the speaker glows around the edges
            free = np.clip(1.02 - cv2.resize(matte, (w // 4, h // 4), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 * 1.02, .004, 1)
            s = cv2.GaussianBlur(s * free[..., None], (0, 0), v["blur"] / 4) / cv2.GaussianBlur(free, (0, 0), v["blur"] / 4)[..., None]
        else:
            s = cv2.GaussianBlur(s, (0, 0), v["blur"] / 4)
        room = cv2.resize(np.clip(s, 0, 255).astype(np.uint8), (w, h))
    if v["dim"] > .004:
        room = cv2.convertScaleAbs(room, alpha=1 - v["dim"])
    if v["mix"] > .004:
        room = cv2.addWeighted(room, 1 - v["mix"], np.full_like(img, _hex(e.get("color")).astype(np.uint8)), v["mix"], 0)
    if v["pdim"] > .004:
        person = cv2.convertScaleAbs(person, alpha=1 - v["pdim"])
    changed = v["blur"] > .5 or v["dim"] > .004 or v["mix"] > .004 or abs(v["sat"] - v["psat"]) > .004
    out = (mix(room, person, matte) if matte is not None else room) if changed else person
    if v["vig"] > .004:
        out = _vignette(out, v["vig"])
    if abs(v["scale"] - 1) > .002 or abs(v["x"]) > .5 or abs(v["y"]) > .5:
        s = v["scale"]
        M = np.float32([[s, 0, (1 - s) * w / 2 + v["x"]], [0, s, (1 - s) * h / 2 + v["y"]]])
        m = np.zeros((h, w), np.uint8)
        r = int(v["radius"])
        x0, y0, x1, y1 = M[0, 2], M[1, 2], M[0, 2] + w * s, M[1, 2] + h * s
        if s < .998:
            p = [int(round(q)) for q in (x0, y0, x1, y1)]
            cv2.rectangle(m, (p[0] + r, p[1]), (p[2] - r, p[3]), 255, -1)
            cv2.rectangle(m, (p[0], p[1] + r), (p[2], p[3] - r), 255, -1)
            for cx, cy in ((p[0] + r, p[1] + r), (p[2] - r, p[1] + r), (p[0] + r, p[3] - r), (p[2] - r, p[3] - r)):
                cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
        else:
            m[max(0, int(y0)):int(y1), max(0, int(x0)):int(x1)] = 255
        s4 = cv2.resize(out, (w // 8, h // 8), interpolation=cv2.INTER_AREA)
        back = cv2.convertScaleAbs(cv2.resize(cv2.GaussianBlur(s4, (0, 0), 6), (w, h)), alpha=.5)
        if e.get("color") and v["mix"] > .5:
            back[:] = _hex(e["color"]).astype(np.uint8)
        out = mix(back, _warp(out, M), m)
        matte = cv2.min(_warp(matte, M, cv2.BORDER_CONSTANT), m) if matte is not None else None
    if e.get("special"):
        out = _special(out, e["special"], e, v)
    return out, matte


def frozen(scenes, t):
    """Pause effects hold one frame: the time whose picture is shown at t."""
    for s in scenes:
        if s.get("special") == "freeze" and s["at"] <= t < s["at"] + s["dur"]:
            return s["at"]
    return t
