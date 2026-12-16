"""Narracion con edge-tts (gratis, sin clave) y tiempos por palabra (WordBoundary)."""
import asyncio, json, subprocess, hashlib, re
from pathlib import Path

VOICE = "es-MX-JorgeNeural"
RATE = "+20%"


async def _one(text, voice, rate, pitch, out):
    import edge_tts
    words = []
    c = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    with open(out, "wb") as f:
        async for ch in c.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                st = ch["offset"] / 1e7
                words.append([st, st + ch["duration"] / 1e7, ch["text"]])
    return words


def dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def _align_display(words, text):
    """Usa la ortografia original (con signos) para los subtitulos: empareja las palabras del TTS con las del texto."""
    toks = text.split()
    out, j = [], 0
    norm = lambda s: re.sub(r"[^\wáéíóúñü]", "", s.lower())
    for w in words:
        disp = w[2]
        for k in range(j, min(j + 4, len(toks))):
            if norm(toks[k]).startswith(norm(w[2])[:3]) or norm(w[2]).startswith(norm(toks[k])[:3]):
                disp = toks[k].strip("¿¡\"«»“”()")
                j = k + 1
                break
        out.append([w[0], w[1], disp])
    return out


def synth_lines(lines, work, voice=VOICE, rate=RATE, pitch="+0Hz", gap=0.06):
    """lines: [texto] -> (wav_total, [{start,end,words:[[s,e,txt] absolutos]}], total)"""
    work = Path(work).resolve(); work.mkdir(parents=True, exist_ok=True)
    timeline, parts, t = [], [], 0.0
    for i, text in enumerate(lines):
        mp3 = work / f"l{i:02d}.mp3"
        words = None
        for attempt in range(3):
            try:
                words = asyncio.run(_one(text, voice, rate, pitch, mp3))
                if mp3.stat().st_size > 1000:
                    break
            except Exception as ex:
                print("[tts] reintento", i, ex, flush=True)
        d = dur(mp3)
        words = _align_display(words or [], text)
        if not words:  # estimacion si no llegaron tiempos
            toks = text.split(); step = d / max(1, len(toks))
            words = [[k * step, (k + 1) * step, w] for k, w in enumerate(toks)]
        # recorta silencio final aprox: la linea termina al final de su ultima palabra + 0.12 s
        end = min(d, words[-1][1] + 0.15)
        wav = work / f"l{i:02d}.wav"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(mp3), "-t", f"{end:.3f}", "-af", f"apad=pad_dur={gap}", "-ar", "44100", "-ac", "1", str(wav)], check=True)
        ln = end + gap
        timeline.append({"start": t, "end": t + ln, "words": [[t + a, t + b, w] for a, b, w in words]})
        parts.append(wav)
        t += ln
    lst = work / "list.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in parts))
    total_wav = work / "narration.wav"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(total_wav)], check=True, cwd=work)
    return total_wav, timeline, t
