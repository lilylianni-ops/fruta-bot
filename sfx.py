"""Efectos de sonido sinteticos (numpy, sin licencias): pop, whoosh, ding, slide whistle, clank, horn, snore, crash, scribble, boing, cash."""
import wave
import numpy as np

SR = 44100
_cache = {}


def _t(d):
    return np.arange(int(SR * d)) / SR


def _env(n, a=0.004, r=0.5):
    e = np.ones(n)
    na = max(int(SR * a), 1)
    e[:na] = np.linspace(0, 1, na)
    e *= np.exp(-np.linspace(0, 1, n) * (5.0 / max(r, 0.02)) * (n / SR))
    return e


def _bp(x, lo, hi):
    f = np.fft.rfft(x)
    fr = np.fft.rfftfreq(len(x), 1 / SR)
    f[(fr < lo) | (fr > hi)] = 0
    return np.fft.irfft(f, len(x))


def _noise(d, seed=1):
    return np.random.default_rng(seed).standard_normal(int(SR * d))


def pop():
    t = _t(0.12); f = 900 * np.exp(-t * 18) + 150
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(len(t), 0.001, 0.09)


def whoosh():
    d = 0.35; x = _bp(_noise(d), 400, 5000)
    n = len(x); return x * np.sin(np.linspace(0, np.pi, n)) ** 2 * 0.6 / (np.abs(x).max() + 1e-9)


def ding():
    t = _t(0.7); y = np.sin(2 * np.pi * 1320 * t) + 0.5 * np.sin(2 * np.pi * 1980 * t) + 0.25 * np.sin(2 * np.pi * 2640 * t)
    return y * _env(len(t), 0.002, 0.6) * 0.45


def slide():
    t = _t(0.5); f = 350 * np.exp(t * 2.8) * (1 + 0.02 * np.sin(2 * np.pi * 7 * t))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, (0.5 - t) * 8) * 0.5


def clank():
    t = _t(0.35); y = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((820, 1), (1130, .8), (1710, .6), (2330, .4)))
    return (y + _bp(_noise(0.35, 3), 2000, 9000) * 0.3) * _env(len(t), 0.001, 0.22) * 0.35


def horn():
    t = _t(0.55); y = np.sign(np.sin(2 * np.pi * 233 * t)) * 0.5 + np.sign(np.sin(2 * np.pi * 293 * t)) * 0.4
    y = _bp(y, 100, 1600)
    return y * np.minimum(1, np.minimum(t * 30, (0.55 - t) * 12)) * 0.5


def snore():
    t = _t(1.0); y = _bp(_noise(1.0, 5), 80, 500) * (0.5 + 0.5 * np.sin(2 * np.pi * 2.0 * t - 1.5)) ** 2
    return y / (np.abs(y).max() + 1e-9) * 0.5


def crash():
    t = _t(0.7); y = _bp(_noise(0.7, 7), 150, 8000) * _env(len(t), 0.001, 0.45) + np.sin(2 * np.pi * 55 * t) * _env(len(t), 0.001, 0.25)
    return y / (np.abs(y).max() + 1e-9) * 0.7


def scribble():
    d = 0.4; x = _bp(_noise(d, 9), 1500, 7000); t = _t(d)
    return x * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 14 * t))) / (np.abs(x).max() + 1e-9) * 0.4


def boing():
    t = _t(0.5); f = 220 + 160 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 4)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(len(t), 0.002, 0.4) * 0.5


def cash():
    t = _t(0.5); y = np.sin(2 * np.pi * 2093 * t) * (t < 0.1) + np.sin(2 * np.pi * 2637 * (t - 0.1)) * (t >= 0.1)
    return y * _env(len(t), 0.001, 0.4) * 0.4


def cheer():
    d = 1.1; t = _t(d); x = _bp(_noise(d, 11), 600, 3200)
    mod = 0.6 + 0.4 * np.sin(2 * np.pi * 7 * t) * np.sin(2 * np.pi * 2.3 * t)
    return x * mod * np.minimum(1, np.minimum(t * 8, (d - t) * 4)) / (np.abs(x).max() + 1e-9) * 0.55


def gasp():
    d = 0.5; t = _t(d); x = _bp(_noise(d, 12), 1200, 5200)
    return x * np.sin(np.linspace(0, np.pi, len(t))) ** 1.5 / (np.abs(x).max() + 1e-9) * 0.5


SOUNDS = {k: v for k, v in dict(pop=pop, whoosh=whoosh, ding=ding, slide=slide, clank=clank, horn=horn, snore=snore, crash=crash,
                                scribble=scribble, boing=boing, cash=cash, cheer=cheer, gasp=gasp).items()}


def get(name):
    if name not in _cache:
        _cache[name] = SOUNDS[name]().astype(np.float32)
    return _cache[name]


def mix_events(events, total, out_path):
    """events: [(segundo_absoluto, nombre, ganancia)] -> WAV mono 44.1 kHz de 'total' segundos. Devuelve la ruta (o None si no hay eventos)."""
    if not events:
        return None
    buf = np.zeros(int(SR * (total + 1)), dtype=np.float32)
    for t, name, g in events:
        if name not in SOUNDS or t < 0:
            continue
        s = get(name) * g
        a = int(t * SR); b = min(a + len(s), len(buf))
        if a < len(buf):
            buf[a:b] += s[: b - a]
    buf = np.tanh(buf * 1.1)[: int(SR * total)]
    with wave.open(str(out_path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((buf * 32767).astype(np.int16).tobytes())
    return out_path
