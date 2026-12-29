import asyncio, random, re, subprocess
from pathlib import Path
import edge_tts
from store import *
import captions

W, H, FPS = 1080, 1920, 30
XF = 0.22  # duracion de cada transicion (s)
TRANSITIONS_CUT = ["slideleft", "slideright", "slideup", "wipeleft", "wiperight", "fadewhite"]
TRANSITIONS = ["slideleft", "zoomin", "circleopen", "slideup", "wipeleft", "smoothright", "fadeblack", "radial"]


def _dur(p):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def _run(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("ffmpeg: " + r.stderr[-2500:])


def find_clips(n):
    d = ep_dir(n) / "clips"
    d.mkdir(parents=True, exist_ok=True)
    fs = [f for f in d.iterdir() if f.suffix.lower() in (".mp4", ".mov", ".webm")]
    return sorted(fs, key=lambda f: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", f.name)])


BEAT_RATE = {"calm": 0, "tense": 5, "action": 16, "impact": 12}


def _default_beat(i, n):
    return "tense" if i == 0 else "impact" if i == n - 1 or i % 3 == 2 else "action"


def beat_rate(beat, base, c):
    """Velocidad de voz segun el ritmo de la escena (config beat_rate puede cambiarlo)."""
    pct = (c.get("beat_rate") or BEAT_RATE).get(beat, 5)
    return f"{pct:+d}%"


# ---------- voz con tiempos por palabra ----------
async def _tts_async(text, voice, rate, out, pitch=None):
    kw = {"pitch": pitch} if pitch else {}
    comm = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary", **kw)
    audio, words = bytearray(), []
    async for ch in comm.stream():
        if ch["type"] == "audio":
            audio += ch["data"]
        elif ch["type"] == "WordBoundary":
            words.append((ch["text"], ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7))
    Path(out).write_bytes(bytes(audio))
    return words


def _estimate_words(text, dur):
    """Respaldo: reparte la duracion segun la longitud de cada palabra."""
    ws = text.split()
    tot = sum(len(w) + 1 for w in ws) or 1
    t, out = 0.08, []
    span = max(dur - 0.2, 0.3)
    for w in ws:
        d = span * (len(w) + 1) / tot
        out.append((w, t, t + d))
        t += d
    return out


def _tts(text, voice, rate, out, pitch=None):
    """Devuelve [(palabra, inicio, fin)] relativos al audio. Reintenta y cae a estimado."""
    last = None
    for _ in range(3):
        try:
            words = asyncio.run(_tts_async(text, voice, rate, out, pitch))
            if Path(out).exists() and Path(out).stat().st_size > 500:
                return words or _estimate_words(text, _dur(out))
        except TypeError:  # edge-tts viejo sin boundary=
            asyncio.run(edge_tts.Communicate(text, voice, rate=rate).save(str(out)))
            return _estimate_words(text, _dur(out))
        except Exception as ex:
            last = ex
    raise RuntimeError(f"edge-tts fallo: {str(last)[:200]}")


def tts_cached(text, voice, rate, pitch, mp3):
    """Voz con cache junto al mp3: el clip (sincronia labial) y el armado final usan EXACTAMENTE el mismo audio."""
    import json as _json
    mp3 = Path(mp3)
    side = mp3.with_suffix(".json")
    key = [text, voice, rate, pitch]
    if mp3.exists() and side.exists():
        try:
            d = _json.loads(side.read_text(encoding="utf-8"))
            if d.get("key") == key:
                return [tuple(w) for w in d["words"]]
        except Exception:
            pass
    words = _tts(text, voice, rate, mp3, pitch)
    side.write_text(_json.dumps({"key": key, "words": words}, ensure_ascii=False), encoding="utf-8")
    return words


def line_voice(e, i, c, beat):
    """(voz, velocidad, tono, es_personaje) de la linea i: la del personaje que habla o la del narrador."""
    if e.get("tts_rate"):
        return e.get("voice") or c.get("voice", "es-DO-RamonaNeural"), e["tts_rate"], None, False
    spk = str(((e.get("speakers") or []) + [""] * 99)[i] or "")
    if spk:
        for ch in e.get("cast") or []:
            if str(ch.get("name", "")).lower() == spk.lower() and ch.get("voice"):
                vv = ch["voice"]
                return vv["voice"], vv.get("rate", "+8%"), vv.get("pitch"), True
    voice, rate = e.get("voice") or c.get("voice", "es-DO-RamonaNeural"), e.get("voice_rate") or c.get("voice_rate", "+5%")
    return voice, beat_rate(beat, rate, c), None, False


def amp_env(mp3, fps=30):
    """Envolvente de amplitud (0-1) por fotograma del audio, para mover la boca del personaje."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp3), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    w = 16000 // fps
    n = len(x) // w
    if n == 0:
        return []
    rms = np.sqrt((x[: n * w].reshape(n, w) ** 2).mean(axis=1))
    hi = np.percentile(rms, 95) or 1.0
    a = np.clip(rms / hi, 0, 1)
    a = np.convolve(a, [0.25, 0.5, 0.25], mode="same")
    return [round(float(t), 3) for t in a]


# ---------- armado ----------
def render_episode(e, clips, d, c):
    """Arma el Short (9:16, 1080x1920) de un episodio. e: dict del episodio, clips: lista de Paths,
    d: carpeta de trabajo/salida, c: config. Devuelve (ruta_final, segundos)."""
    d = Path(d)
    d.mkdir(parents=True, exist_ok=True)
    lines = e["narration"]
    clips = list(clips)[: len(lines)]
    n = len(clips)
    if n == 0:
        raise RuntimeError("sin clips")
    voice, rate = e.get("voice") or c.get("voice", "es-DO-RamonaNeural"), e.get("voice_rate") or c.get("voice_rate", "+5%")
    cta_voice = "" if c.get("loop_ending", True) else c.get("cta_voice", "")
    question = ("" if c.get("loop_ending", True) else (e.get("question") or "")).strip()
    if question and not cta_voice:
        cta_voice = question
    elif question and cta_voice:
        cta_voice = f"{question} {cta_voice}"

    beats = [(e.get("beats") or [])[i] if i < len(e.get("beats") or []) else _default_beat(i, n) for i in range(n)]
    # 1) voz por linea + tiempos (las escenas de accion se hablan mas rapido)
    segs, words_abs, t = [], [], 0.0
    for i, line in enumerate(lines[:n]):
        text = (e.get("tts") or lines)[i] if i < len(e.get("tts") or lines) else line
        text = text + ((". " + cta_voice) if (i == n - 1 and cta_voice) else "")
        mp3 = d / f"a{i + 1}.mp3"
        voice_i, rate_i, pitch_i, _isch = line_voice(e, i, c, beats[i])
        w = tts_cached(text, voice_i, rate_i, pitch_i, mp3)
        L = max(_dur(mp3) + float(e.get("seg_pad", 0.28)), float(e.get("min_scene", c.get("min_scene", 1.8))))
        sm = (e.get("seg_min") or [])
        if i < len(sm):
            L = max(L, float(sm[i]))
        if i == n - 1:
            L = max(L, float(e.get("min_last", 0)))
        words_abs += [(x[0], t + x[1], t + x[2]) for x in w]
        segs.append({"i": i, "audio": mp3, "L": L, "S": t, "text": text})
        t += L
    total = t

    # 2) subtitulos ASS: gancho + palabras + CTA + barra de progreso
    cta = e["cta_text"] if "cta_text" in e else c.get("cta_text", "▶ Suscríbete · sigue la novela")
    (d / "subs.ass").write_text(captions.build_ass(
        words_abs, total, hook=e.get("hook", ""), hook_secs=c.get("hook_seconds", 2.2),
        cta=cta, cta_secs=c.get("cta_seconds", 2.8), progress=c.get("progress_bar", True),
        keywords=[k for ks in (e.get("keywords") or []) for k in ks], plain=bool(e.get("caption_plain")), cap_y=int(e.get("cap_y") or 1250),
        callouts=[(s["S"] + 0.15, min(s["S"] + s["L"] - 0.1, s["S"] + 2.6), (e.get("callouts") or [])[s["i"]])
                  for s in segs if s["i"] < len(e.get("callouts") or []) and (e.get("callouts") or [])[s["i"]]]), encoding="utf-8")

    # 3) emojis por escena (PNG con transparencia)
    emojis = []
    given = e.get("emojis") or []
    if c.get("emojis", True) and e.get("renderer") != "cutout":
        for s in segs:
            em = captions.pick_emoji(s["text"], s["i"], given[s["i"]] if s["i"] < len(given) else None)
            png = captions.emoji_png(em, d / f"emoji{s['i']}.png")
            if png:
                emojis.append((png, s["S"] + 0.25, s["S"] + s["L"] - 0.1))

    # 4) video: escenas + transiciones xfade + color + emojis + ASS
    inputs, fc = [], []
    hits = []  # (tiempo, volumen) de golpes de sonido
    for k, (s, clip) in enumerate(zip(segs, clips)):
        V = s["L"] + (XF / 2 if k > 0 else 0) + (XF / 2 if k < n - 1 else 0)
        inputs += ["-i", str(Path(clip).resolve())]
        P = segs[k]["S"] - (XF / 2 if k > 0 else 0)  # inicio de la escena en la linea de tiempo
        fc.append(f"[{k}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setsar=1,"
                  f"tpad=stop_mode=clone:stop_duration=12,trim=duration={V:.3f},setpts=PTS-STARTPTS,fps={FPS},settb=AVTB,format=yuv420p[b{k}]")
        beat = beats[k]
        if beat == "action" and c.get("punch_cuts", True) and e.get("renderer") != "cutout":
            h = V * 0.5  # corte seco con acercamiento a mitad de la escena
            fc.append(f"[b{k}]split=2[sa{k}][sb{k}];[sa{k}]trim=0:{h:.3f},setpts=PTS-STARTPTS[pa{k}];"
                      f"[sb{k}]trim=start={h:.3f},setpts=PTS-STARTPTS,crop=iw/1.1:ih/1.1,scale={W}:{H},setsar=1[pb{k}];"
                      f"[pa{k}][pb{k}]concat=n=2:v=1:a=0,fps={FPS},settb=AVTB,format=yuv420p[v{k}]")
            hits.append((P + h, 0.55))
        else:
            fc.append(f"[b{k}]null[v{k}]")
        if beat == "impact" and e.get("renderer") != "cutout":
            hits.append((max(segs[k]["S"], 0.0), 1.0))
    cur = "v0"
    rnd = random.Random(e.get("n", 0))
    trans_times = []
    for k in range(1, n):
        off = segs[k]["S"] - XF / 2
        trs = TRANSITIONS_CUT if e.get("renderer") == "cutout" else TRANSITIONS
        tr = trs[(k + rnd.randrange(len(trs))) % len(trs)]
        fc.append(f"[{cur}][v{k}]xfade=transition={tr}:duration={XF}:offset={off:.3f}[x{k}]")
        cur = f"x{k}"
        trans_times.append(off)
    fc.append(f"[{cur}]eq=contrast=1.08:saturation=1.12:brightness=0.0,unsharp=5:5:0.4[g]")
    cur = "g"
    base = n
    for j, (png, a, b) in enumerate(emojis):
        inputs += ["-loop", "1", "-i", str(png)]
        fc.append(f"[{cur}][{base + j}:v]overlay=x=W-w-60:y='820+16*sin(7*t)':enable='between(t,{a:.2f},{b:.2f})':shortest=0[e{j}]")
        cur = f"e{j}"
    if e.get("no_captions"):      # el video dibuja sus propios rotulos cineticos
        fc.append(f"[{cur}]format=yuv420p[out]")
    else:
        fc.append(f"[{cur}]ass=subs.ass:fontsdir={captions.FONTS_DIR},format=yuv420p[out]")
    vid = d / "video_noaudio.mp4"
    _run(["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[out]", "-t", f"{total:.3f}",
          "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-maxrate", "9M", "-bufsize", "18M", "-pix_fmt", "yuv420p", "-an",
          str(vid)], d)

    # 5) audio: voz + musica con ducking + whooshes en cada transicion
    aud = d / "mix.m4a"
    ain, afc = [], []
    for k, s in enumerate(segs):
        ain += ["-i", str(s["audio"])]
        afc.append(f"[{k}:a]aresample=44100,aformat=channel_layouts=stereo,apad=whole_dur={s['L']:.3f},atrim=0:{s['L']:.3f}[s{k}]")
    afc.append("".join(f"[s{k}]" for k in range(n)) + f"concat=n={n}:v=0:a=1[voice]")
    mix_in = ["voice"]
    idx = n
    music = None
    bgm = ROOT / "bgm"
    tracks = [p for p in (bgm.iterdir() if bgm.exists() else []) if p.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg")]
    combo = e.get("combo") or {}
    if c.get("music_mode", "synth") == "synth" and c.get("music_volume", 0.12) > 0:
        import music as _music
        try:  # musica propia sintetizada: estilo segun el combo del video (sin licencias)
            music = _music.make_track(combo.get("music", "marimba"), combo.get("seed", e.get("n", 0)), total + 2, d / "music.wav")
        except Exception as ex:
            print("musica sintetica fallo:", str(ex)[:120], flush=True)
    elif tracks and c.get("music_volume", 0.12) > 0:
        music = random.Random(e.get("n", 0)).choice(sorted(tracks))
    if music:
        ain += ["-stream_loop", "-1", "-i", str(music)]
        afc.append(f"[voice]asplit=2[vm][vs]")
        afc.append(f"[{idx}:a]aresample=44100,aformat=channel_layouts=stereo,volume={c.get('music_volume', 0.12)}[mus]")
        afc.append("[mus][vs]sidechaincompress=threshold=0.03:ratio=10:attack=15:release=300[duck]")
        mix_in = ["vm", "duck"]
        idx += 1
    whoosh = captions.make_whoosh(d / "whoosh.wav") if (c.get("sfx", True) and trans_times and e.get("renderer") != "cutout") else None
    if whoosh:
        ain += ["-i", str(whoosh)]
        m = len(trans_times)
        afc.append(f"[{idx}:a]aresample=44100,aformat=channel_layouts=stereo,volume=0.55,asplit={m}" + "".join(f"[w{q}]" for q in range(m)))
        for q, tt in enumerate(trans_times):
            ms = max(int((tt - 0.05) * 1000), 0)
            afc.append(f"[w{q}]adelay={ms}|{ms}[wd{q}]")
            mix_in.append(f"wd{q}")
    impact = captions.make_impact(d / "impact.wav") if (c.get("sfx", True) and hits) else None
    if impact:
        idx += 1 if whoosh else 0
        ain += ["-i", str(impact)]
        m = len(hits)
        afc.append(f"[{idx}:a]aresample=44100,aformat=channel_layouts=stereo,asplit={m}" + "".join(f"[h{q}]" for q in range(m)))
        for q, (tt, vol) in enumerate(hits):
            ms = max(int(tt * 1000), 0)
            afc.append(f"[h{q}]adelay={ms}|{ms},volume={vol}[hd{q}]")
            mix_in.append(f"hd{q}")
    if e.get("renderer") == "cutout" and c.get("sfx", True):      # efectos de cada escena (pop, ding, whoosh, crash...)
        import sfx as _sfx, json as _json
        events = []
        for s_, clip_ in zip(segs, clips):
            f_ = Path(clip_).with_suffix(".sfx.json")
            if f_.exists():
                events += [(s_["S"] + t_, nm, g_) for t_, nm, g_ in _json.loads(f_.read_text())]
        sw = _sfx.mix_events(events, total, d / "sfx.wav")
        if sw:
            k_in = ain.count("-i")
            ain += ["-i", str(sw)]
            afc.append(f"[{k_in}:a]aresample=44100,aformat=channel_layouts=stereo,volume=0.9[sfxm]")
            mix_in.append("sfxm")
    afc.append("".join(f"[{x}]" for x in mix_in) + f"amix=inputs={len(mix_in)}:normalize=0:duration=longest,"
               f"atrim=0:{total:.3f},alimiter=limit=0.95[aout]")
    _run(["ffmpeg", "-y", *ain, "-filter_complex", ";".join(afc), "-map", "[aout]", "-c:a", "aac", "-b:a", "160k", str(aud)], d)

    # 6) mux final + portada (fotograma con el gancho)
    final = d / "final.mp4"
    _run(["ffmpeg", "-y", "-i", str(vid), "-i", str(aud), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "copy",
          "-movflags", "+faststart", "-shortest", str(final)], d)
    try:
        frame = d / "thumb_frame.png"
        _run(["ffmpeg", "-y", "-ss", "0.9", "-i", str(final), "-frames:v", "1", str(frame)], d)
        import thumbs
        thumbs.make(frame, d / "thumb.jpg", e.get("hook") or "", e.get("title", ""),
                    c.get("channel_name", ""))
        frame.unlink(missing_ok=True)
    except Exception:
        try:
            _run(["ffmpeg", "-y", "-ss", "0.9", "-i", str(final), "-frames:v", "1", "-q:v", "2", str(d / "thumb.jpg")], d)
        except Exception:
            pass
    return final, total


def assemble(n):
    c, e, d = cfg(), ep_load(n), ep_dir(n)
    return render_episode(e, find_clips(n), d, c)
