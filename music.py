"""Musica de fondo SINTETIZADA (sin licencias, sin descargas): 10 estilos x semilla = pistas distintas.
Genera un WAV estereo de 44.1 kHz con numpy: melodia + bajo + percusion simple."""
import math, random, wave
import numpy as np

SR = 44100
SCALES = {"major": [0, 2, 4, 5, 7, 9, 11], "pent": [0, 2, 4, 7, 9], "dorian": [0, 2, 3, 5, 7, 9, 10],
          "mixo": [0, 2, 4, 5, 7, 9, 10], "minpent": [0, 3, 5, 7, 10]}
# estilo -> (escala, bpm, onda, tono base midi, percusion, densidad)
STYLE = {
    "marimba": ("pent", 118, "marimba", 60, "soft", 0.8), "chip": ("major", 140, "square", 64, "kick", 0.9),
    "pizz": ("major", 126, "pluck", 60, "none", 0.7), "flute": ("dorian", 96, "flute", 62, "none", 0.6),
    "funk": ("mixo", 108, "pluck", 52, "kick", 0.8), "island": ("pent", 104, "marimba", 62, "soft", 0.75),
    "march": ("major", 112, "square", 58, "kick", 0.85), "lullaby": ("pent", 84, "bell", 72, "none", 0.55),
    "disco": ("minpent", 124, "pluck", 57, "kick", 0.9), "western": ("mixo", 100, "pluck", 55, "soft", 0.7),
    "reggae": ("mixo", 92, "pluck", 55, "soft", 0.7), "tango": ("minpent", 110, "pluck", 57, "soft", 0.8),
    "jazz": ("mixo", 120, "pluck", 60, "soft", 0.75), "lofi": ("minpent", 80, "bell", 62, "none", 0.5),
    "surf": ("major", 130, "pluck", 62, "kick", 0.85), "bossa": ("pent", 110, "marimba", 60, "soft", 0.7),
}


def _hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def _note(wave_kind, f, dur, vel=0.5):
    n = int(SR * dur)
    t = np.arange(n) / SR
    if wave_kind == "square":
        x = np.sign(np.sin(2 * math.pi * f * t)) * 0.5
        env = np.exp(-t * 3.5)
    elif wave_kind == "flute":
        x = np.sin(2 * math.pi * f * t) + 0.2 * np.sin(2 * math.pi * 2 * f * t)
        env = np.minimum(t / 0.05, 1) * np.exp(-t * 1.6)
    elif wave_kind == "bell":
        x = np.sin(2 * math.pi * f * t) + 0.5 * np.sin(2 * math.pi * 2.76 * f * t) * np.exp(-t * 6)
        env = np.exp(-t * 2.2)
    elif wave_kind == "pluck":
        x = np.sin(2 * math.pi * f * t) + 0.5 * np.sin(2 * math.pi * 2 * f * t) + 0.25 * np.sin(2 * math.pi * 3 * f * t)
        env = np.exp(-t * 7)
    else:  # marimba
        x = np.sin(2 * math.pi * f * t) + 0.35 * np.sin(2 * math.pi * 4 * f * t) * np.exp(-t * 12)
        env = np.exp(-t * 6)
    return (x * env * vel).astype(np.float32)


def _mix(buf, snd, at):
    i = int(at * SR)
    j = min(len(buf), i + len(snd))
    if i < len(buf):
        buf[i:j] += snd[: j - i]


def make_track(style, seed, seconds, out_path):
    scale_k, bpm, wk, base, perc, dens = STYLE.get(style, STYLE["marimba"])
    rng = random.Random(f"{style}-{seed}")
    scale = SCALES[scale_k]
    root = base + rng.choice([-2, 0, 2, 3, 5])
    beat = 60.0 / bpm
    buf = np.zeros(int(SR * (seconds + 1.5)), dtype=np.float32)
    bass = np.zeros_like(buf)
    perc_buf = np.zeros_like(buf)
    steps = int(seconds / (beat / 2)) + 2
    prog = [0, 3, 4, 3] if scale_k != "minpent" else [0, 5, 3, 4]
    motif = [rng.choice(range(len(scale) * 2)) for _ in range(8)]
    for s in range(steps):
        tt = s * beat / 2
        bar = (s // 8) % len(prog)
        chord_root = root - 12 + scale[prog[bar] % len(scale)]
        if s % 2 == 0:  # bajo en cada pulso
            _mix(bass, _note("pluck", _hz(chord_root + (7 if (s // 2) % 4 == 2 else 0)), beat * 0.9, 0.55), tt)
        if rng.random() < dens:  # melodia
            k = motif[s % 8] if rng.random() < 0.7 else rng.choice(range(len(scale) * 2))
            deg = scale[k % len(scale)] + 12 * (k // len(scale))
            _mix(buf, _note(wk, _hz(root + deg), beat * rng.choice([0.5, 0.5, 1.0]), 0.42), tt)
        if perc != "none":
            if s % 2 == 0 and (perc == "kick" or s % 4 == 0):
                _mix(perc_buf, _note("pluck", 60.0, 0.14, 0.9) * 0.7, tt)
            if s % 2 == 1:
                n = int(SR * 0.04)
                _mix(perc_buf, (np.random.default_rng(s).normal(0, 0.15, n) * np.exp(-np.arange(n) / (SR * 0.01))).astype(np.float32), tt)
    mix = buf + bass * 0.9 + perc_buf * 0.5
    mix = mix[: int(SR * seconds)]
    fade = int(SR * 0.6)
    mix[-fade:] *= np.linspace(1, 0, fade)
    mix /= max(np.abs(mix).max(), 1e-6) / 0.8
    st = np.stack([mix, np.roll(mix, int(SR * 0.012))], axis=1)  # ligero ensanche estereo
    pcm = (st * 32767).astype("<i2")
    with wave.open(str(out_path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return out_path
