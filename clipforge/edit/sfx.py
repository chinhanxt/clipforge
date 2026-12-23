"""Sound effects made in code: no sample files, nothing to license. sound(name) -> mono float32 at 48 kHz, peak 1."""
from functools import lru_cache

import numpy as np

SR = 48000


def _t(d):
    return np.arange(int(SR * d)) / SR


def _env(t, a, r):
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / r)


def _noise(n, lo, hi, seed=1):
    x = np.fft.rfft(np.random.default_rng(seed).standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    x *= 1 / (1 + np.exp(-(f - lo) / (lo * .12 + 20))) * (1 / (1 + np.exp((f - hi) / (hi * .12 + 20))))
    y = np.fft.irfft(x, n)
    return y / (np.abs(y).max() + 1e-9)


def _sweep(t, a, b, curve=1.0):
    k = (t / t[-1]) ** curve
    return np.sin(2 * np.pi * np.cumsum(a * (b / a) ** k) / SR)


def _bell(t, f, r):
    return sum(np.sin(2 * np.pi * f * m * t) * a * np.exp(-t / (r / m ** .7)) for m, a in ((1, 1), (2.01, .45), (3.02, .22), (5.4, .1)))


def _tick():
    t = _t(.06)
    return _bell(t, 2100, .012) * .7 + _noise(len(t), 3000, 9000) * np.exp(-t / .004) * .5


def _pop():
    t = _t(.14)
    return _sweep(t, 330, 900, .6) * _env(t, .003, .028)


def _hit():
    t = _t(.5)
    return _sweep(t, 150, 42, .35) * _env(t, .002, .12) + _noise(len(t), 900, 6000, 2) * np.exp(-t / .022) * .55


def _boom():
    t = _t(1.1)
    return _sweep(t, 95, 32, .4) * _env(t, .004, .34) + _noise(len(t), 40, 260, 3) * np.exp(-t / .2) * .35


def _whoosh():
    t = _t(.42)
    e = np.sin(np.pi * (t / t[-1]) ** .8) ** 2
    k = (t / t[-1])
    return (_noise(len(t), 300, 1400, 4) * (1 - k) + _noise(len(t), 1200, 6000, 5) * k) * e


def _soft():
    t = _t(.3)
    return _noise(len(t), 400, 2600, 6) * np.sin(np.pi * t / t[-1]) ** 2 * .8 + np.sin(2 * np.pi * 520 * t) * _env(t, .02, .06) * .25


def _chime():
    t = _t(.9)
    return _bell(t, 1046, .26) + np.roll(_bell(t, 1568, .24), int(.08 * SR)) * (t > .08) * .8


def _rise():
    t = _t(.75)
    return (_sweep(t, 220, 880, 1.2) * .5 + _noise(len(t), 1500, 7000, 7) * .5) * (t / t[-1]) ** 2 * np.minimum(1, (t[-1] - t) / .03)


def _stinger():
    t = _t(.8)
    a = sum(np.sin(2 * np.pi * f * t) for f in (220, 277, 330)) / 3 * _env(t, .004, .13)
    b = sum(np.sin(2 * np.pi * f * t) for f in (330, 415, 494)) / 3 * _env(t, .004, .2)
    return a + np.roll(b, int(.14 * SR)) * (t > .14) + _hit()[:1].sum() * 0


def _shimmer():
    t = _t(1.0)
    out = np.zeros_like(t)
    for i, f in enumerate((1318, 1568, 2093, 2637, 3136)):
        d = i * .055
        out += np.where(t > d, _bell(np.maximum(0, t - d), f, .16), 0) * .5
    return out


def _paper():
    t = _t(.28)
    g = np.abs(np.interp(t, np.linspace(0, t[-1], 24), np.random.default_rng(8).random(24)))
    return _noise(len(t), 1800, 9000, 9) * g * np.sin(np.pi * t / t[-1])


def _scribble():
    t = _t(.5)
    return _noise(len(t), 1600, 5200, 10) * (.35 + .65 * np.abs(np.sin(2 * np.pi * 7.5 * t))) * np.sin(np.pi * t / t[-1]) ** .5 * .7


def _boing():
    t = _t(.5)
    return np.sin(2 * np.pi * np.cumsum(240 + 120 * np.sin(2 * np.pi * 9 * t) * np.exp(-t / .16)) / SR) * _env(t, .004, .15)


def _type():
    out = np.zeros(int(SR * .5))
    for i in range(6):
        c = _tick() * (.6 + .4 * ((i * 7) % 5) / 4)
        a = int(SR * (i * .072 + .006 * (i % 3)))
        out[a:a + len(c)] += c[:len(out) - a]
    return out


def _glitch():
    t = _t(.32)
    gate = (np.random.default_rng(11).random(32) > .45).repeat(len(t) // 32 + 1)[:len(t)]
    return (np.sign(np.sin(2 * np.pi * 180 * t)) * .4 + _noise(len(t), 1000, 8000, 12) * .7) * gate * np.exp(-t / .3)


def _shutter():
    t = _t(.2)
    c = _noise(len(t), 1200, 9000, 13)
    return c * np.exp(-t / .012) + np.roll(c * np.exp(-t / .02), int(.075 * SR)) * (t > .075) * .8


MAKE = {n[1:]: f for n, f in list(globals().items()) if n.startswith("_") and callable(f) and n[1:] in
        ("tick", "pop", "hit", "boom", "whoosh", "soft", "chime", "rise", "stinger", "shimmer", "paper", "scribble", "boing", "type", "glitch", "shutter")}
NAMES = sorted(MAKE)


@lru_cache(maxsize=None)
def sound(name):
    y = MAKE[name]().astype(np.float32)
    n = min(len(y) // 4, 240)
    y[-n:] *= np.linspace(1, 0, n, dtype=np.float32)
    return y / (np.abs(y).max() + 1e-9)


def bed(cues, dur, gain):
    """All cues of a clip as one mono track. gain = level in dBFS of a cue at gain 0."""
    out = np.zeros(int(SR * dur) + SR, np.float32)
    last = {}
    for c in cues:
        if c["name"] not in MAKE or c["t"] - last.get(c["name"], -9) < .09:
            continue
        last[c["name"]] = c["t"]
        y, a = sound(c["name"]) * 10 ** ((gain + c.get("gain", 0)) / 20), int(c["t"] * SR)
        y = y[:len(out) - a]
        out[a:a + len(y)] += y
    return np.clip(out[:int(SR * dur)], -1, 1)
