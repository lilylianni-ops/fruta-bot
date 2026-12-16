"""Musica de suspenso sintetizada + efectos (pop, boing, whoosh, clonk, crack...) todo con numpy: gratis y sin licencias."""
import math, wave, random
import numpy as np

SR = 44100


def _t(d):
    return np.arange(int(SR * d)) / SR


def _env(n, a=0.005, r=0.3):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(r, 1e-4))


def _noise(d, seed=0):
    return np.random.default_rng(seed).normal(0, 1, int(SR * d))


def _lp(x, k=8):
    return np.convolve(x, np.ones(k) / k, mode="same")


def s_pop():
    t = _t(0.12); f = 900 * np.exp(-t * 25) + 300
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(len(t), 0.002, 0.04) * 0.8


def s_boing():
    t = _t(0.45); f = 220 + 160 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 4) + 120 * t
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(len(t), 0.003, 0.18) * 0.7


def s_whoosh():
    n = _noise(0.4, 2); t = _t(0.4)
    x = _lp(n, 6) - _lp(n, 40)
    return x * np.sin(np.pi * t / 0.4) ** 2 * 0.5


def s_clonk():
    t = _t(0.35)
    x = (np.sin(2 * np.pi * 180 * t) + 0.6 * np.sin(2 * np.pi * 463 * t) + 0.4 * np.sin(2 * np.pi * 1210 * t)) * _env(len(t), 0.001, 0.07)
    return x * 0.6 + _lp(_noise(0.35, 3), 3) * _env(len(t), 0.001, 0.02) * 0.4


def s_crack():
    out = np.zeros(int(SR * 0.7))
    rnd = random.Random(4)
    for k in range(9):
        a = int(SR * rnd.uniform(0, 0.45)); n = int(SR * 0.05)
        out[a:a + n] += _noise(0.05, k)[:len(out[a:a + n])] * _env(n, 0.0005, 0.008)[:len(out[a:a + n])] * rnd.uniform(0.4, 1)
    t = _t(0.7)
    return out * 0.8 + np.sin(2 * np.pi * 60 * t) * _env(len(t), 0.01, 0.25) * 0.4


def s_splash():
    n = _noise(1.0, 7); t = _t(1.0)
    return (_lp(n, 3) * _env(len(t), 0.01, 0.35) * 0.6 + np.sin(2 * np.pi * 90 * t) * _env(len(t), 0.005, 0.2) * 0.5)


def s_ding():
    t = _t(0.8)
    return (np.sin(2 * np.pi * 1320 * t) + 0.4 * np.sin(2 * np.pi * 2640 * t)) * _env(len(t), 0.002, 0.25) * 0.4


def s_impact():
    t = _t(0.6); f = 120 * np.exp(-t * 6) + 40
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(len(t), 0.001, 0.25) * 0.9 + _lp(_noise(0.6, 9), 4) * _env(len(t), 0.001, 0.05) * 0.4


def s_tick():
    t = _t(0.05)
    return np.sin(2 * np.pi * 2400 * t) * _env(len(t), 0.0005, 0.01) * 0.4


def s_wind():
    n = _noise(1.5, 11); t = _t(1.5)
    return (_lp(n, 60) * 3) * np.sin(np.pi * t / 1.5) * 0.4


def s_horn():
    t = _t(0.6)
    x = np.sign(np.sin(2 * np.pi * 330 * t)) * 0.3 + np.sign(np.sin(2 * np.pi * 415 * t)) * 0.3
    return _lp(x, 6) * np.minimum(1, (0.6 - t) * 20) * 0.5


def s_engine():
    t = _t(1.2)
    return _lp(np.sign(np.sin(2 * np.pi * (45 + 6 * np.sin(2 * np.pi * 3 * t)) * t)), 20) * 0.35


def s_laugh():
    out = []
    for k in range(4):
        t = _t(0.13)
        out.append(np.sin(2 * np.pi * (300 - k * 20) * t) * np.sin(np.pi * t / 0.13) * 0.4)
        out.append(np.zeros(int(SR * 0.05)))
    return np.concatenate(out)


SFX = {"pop": s_pop, "boing": s_boing, "whoosh": s_whoosh, "swoosh": s_whoosh, "clonk": s_clonk, "crack": s_crack, "glass": s_crack,
       "splash": s_splash, "ding": s_ding, "impact": s_impact, "tick": s_tick, "wind": s_wind, "horn": s_horn, "engine": s_engine, "laugh": s_laugh}
_cache = {}


def sfx(name):
    if name not in _cache:
        _cache[name] = SFX.get(name, s_pop)().astype(np.float32)
    return _cache[name]


def music_bed(seconds, seed=0):
    """Cama de suspenso: pulso de bajo en menor, ostinato pizzicato, tic de hi-hat, pad grave. 112 bpm."""
    rnd = random.Random(seed)
    bpm = 112 + rnd.choice([-6, 0, 6]); beat = 60 / bpm
    n = int(SR * (seconds + 1)); out = np.zeros(n, np.float32)
    root = rnd.choice([45, 47, 48, 50])  # La, Si, Do, Re graves
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    prog = [0, 0, -4, -2] if rnd.random() < 0.5 else [0, 1, 0, -2]
    pattern = [0, 7, 12, 7, 3, 7, 12, 15]
    step = beat / 2
    k = 0; t0 = 0.0
    while t0 < seconds:
        bar = int(t0 / (beat * 4)) % 4
        r = root + prog[bar]
        a = int(t0 * SR)
        # pizzicato
        d = 0.22; tt = _t(d)
        m = r + 12 + pattern[k % 8]
        note = (np.sin(2 * np.pi * hz(m) * tt) + 0.3 * np.sin(4 * np.pi * hz(m) * tt)) * np.exp(-tt * 14) * 0.22
        out[a:a + len(note)] += note[: n - a]
        # bajo en negras
        if k % 2 == 0:
            d = beat * 0.9; tt = _t(d)
            b = np.sin(2 * np.pi * hz(r) * tt) * np.exp(-tt * 3) * 0.35
            out[a:a + len(b)] += b[: n - a]
        # hi-hat
        hh = _noise(0.03, k) * _env(int(SR * 0.03), 0.0005, 0.008) * (0.08 if k % 2 else 0.04)
        hh = hh - _lp(hh, 4)
        out[a:a + len(hh)] += hh[: n - a]
        # golpe de bombo cada compas
        if k % 8 == 0:
            tt = _t(0.25); f = 90 * np.exp(-tt * 18) + 45
            kick = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 10) * 0.5
            out[a:a + len(kick)] += kick[: n - a]
        k += 1; t0 += step
    tt = np.arange(n) / SR
    out += (np.sin(2 * np.pi * hz(root - 12) * tt) * 0.06 + np.sin(2 * np.pi * hz(root - 5) * tt) * 0.03) * (0.6 + 0.4 * np.sin(2 * np.pi * tt / 8))
    out = out[: int(SR * seconds)]
    out /= max(1e-6, np.abs(out).max())
    fade = int(SR * 0.8); out[-fade:] *= np.linspace(1, 0, fade)
    return out


def write_wav(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def read_wav(path):
    with wave.open(str(path)) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32767
        if w.getnchannels() == 2:
            a = a.reshape(-1, 2).mean(1)
    return a


def mix(narration_wav, total, events, out_path, music_vol=0.13, seed=0):
    """events: [(t, nombre, ganancia)]. Devuelve WAV final (voz + musica con ducking leve + sfx)."""
    v = read_wav(narration_wav)
    n = int(SR * total)
    buf = np.zeros(n, np.float32)
    buf[: min(n, len(v))] += v[:n] * 1.0
    m = music_bed(total, seed)
    env = np.abs(v[:n]) if len(v) >= n else np.pad(np.abs(v), (0, n - len(v)))
    env = np.convolve(env, np.ones(4410) / 4410, mode="same")
    duck = 1 - np.clip(env * 4, 0, 0.45)
    buf += m[:n] * music_vol * duck[: len(m[:n])]
    for t, name, g in events:
        s = sfx(name) * g
        a = int(t * SR); b = min(n, a + len(s))
        if 0 <= a < n:
            buf[a:b] += s[: b - a]
    buf = np.tanh(buf * 1.05) * 0.95
    write_wav(out_path, buf)
    return out_path


def envelope(narration_wav, fps=30):
    v = read_wav(narration_wav)
    hop = SR // fps
    k = len(v) // hop
    return np.array([np.sqrt(np.mean(v[i * hop:(i + 1) * hop] ** 2)) for i in range(k)])
