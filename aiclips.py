import os, re, random, urllib.parse
from pathlib import Path
from store import *
import video

IMG_MODELS = [
    "gemini-2.5-flash-image",
    "gemini-3.1-flash-image",
    "gemini-3.1-flash-lite-image",
    "gemini-3-pro-image",
]


def _gen_image(prompt, out_png):
    from google import genai
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    last = None
    for model in IMG_MODELS:
        try:
            r = client.models.generate_content(model=model, contents=prompt)
            for cand in r.candidates or []:
                for part in cand.content.parts or []:
                    data = getattr(getattr(part, "inline_data", None), "data", None)
                    if data:
                        Path(out_png).write_bytes(data)
                        return model
            last = RuntimeError(f"{model}: no devolvio imagen")
        except Exception as e:
            last = e
            print(f"[img] {model} fallo: {str(e)[:140]}", flush=True)
            if "429" in str(e) or "404" in str(e) or "not found" in str(e).lower():
                continue
            break
    raise last


def _gen_pollinations(prompt, out_png):
    """Respaldo gratis y sin clave (image.pollinations.ai). Calidad variable."""
    import requests
    url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt[:700]) +
           f"?width=1080&height=1920&nologo=true&seed={random.randint(1, 10**6)}")
    r = requests.get(url, timeout=90)
    r.raise_for_status()
    if "image" not in (r.headers.get("Content-Type") or "") or len(r.content) < 5000:
        raise RuntimeError("pollinations no devolvio imagen")
    Path(out_png).write_bytes(r.content)
    try:  # recorta la franja inferior con la marca de agua
        from PIL import Image
        im = Image.open(out_png)
        im.crop((0, 0, im.width, int(im.height * 0.93))).save(out_png)
    except Exception:
        pass
    return "pollinations"


def _gen_svg(prompt):
    from story import _gen
    ask = ("Genera UNA sola ilustracion SVG para un Short vertical 9:16. "
           "Estilo: cartoon plano tipo novela grafica dominicana, colores vivos, sin texto ni letras. "
           "Devuelve SOLO codigo, sin explicaciones, empezando con <svg y terminando con </svg>. "
           "Incluye viewBox='0 0 1080 1920' width='1080' height='1920'. "
           "Escena: " + prompt)
    txt = _gen(ask)
    m = re.search(r"<svg.*?</svg>", txt or "", re.S)
    if not m:
        raise RuntimeError("Gemini no devolvio SVG")
    svg = m.group(0)
    if "viewBox" not in svg:
        svg = svg.replace("<svg", "<svg viewBox='0 0 1080 1920' width='1080' height='1920'", 1)
    return svg


def _svg_to_png(svg, svg_path, out_png):
    Path(svg_path).write_text(svg, encoding="utf-8")
    video._run(["rsvg-convert", "-w", "1080", "-h", "1920", str(svg_path), "-o", str(out_png)], Path(svg_path).parent)


def _gen_local(short, out_png, seed=0, props=None, action="", neg=None):
    import localimg, prompts
    if not localimg.available():
        raise RuntimeError("generador local no instalado (torch/diffusers)")
    how, sc = localimg.generate_checked(short, neg or prompts.SHORT_NEG, out_png, seed=seed, props=props, action=action)
    if sc is not None:
        print(f"[propcheck] puntaje objeto/accion: {sc:.2f}", flush=True)
    return how


def _art(prompt, out_png, allow_svg=True, short=None, seed=0, props=None, action="", neg=None):
    """Cadena de proveedores (config image_providers): gemini -> local (SD en CPU, gratis y sin claves) -> svg.
    'pollinations' existe pero esta APAGADO por defecto: su API anonima a veces devuelve imagenes ajenas al prompt."""
    order = cfg().get("image_providers", ["gemini", "local"])
    last = None
    for prov in order:
        try:
            if prov == "gemini" and os.getenv("GEMINI_API_KEY"):
                return _gen_image(prompt, out_png)
            if prov == "local":
                return _gen_local(short or prompt[:300], out_png, seed, props, action, neg)
            if prov == "pollinations":
                return _gen_pollinations(prompt, out_png)
        except Exception as e:
            last = e
            print(f"[img] proveedor {prov} fallo: {str(e)[:140]}", flush=True)
    if not allow_svg:
        raise RuntimeError("sin imagen IA disponible (se reintenta en la proxima corrida): " + str(last)[:120])
    svg = _gen_svg(prompt)
    svg_path = Path(out_png).with_suffix(".svg")
    _svg_to_png(svg, svg_path, out_png)
    svg_path.unlink(missing_ok=True)
    return "svg"


# Movimientos de camara (Ken Burns) que se alternan por escena. 150 frames a 30 fps.
_MOTIONS = [
    "z='min(1+0.0017*on,1.28)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",                       # zoom in centro
    "z='max(1.28-0.0017*on,1.0)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",                     # zoom out
    "z='1.22':x='(iw-iw/zoom)*on/150':y='ih/2-(ih/zoom/2)'",                                     # paneo izq -> der
    "z='1.22':x='(iw-iw/zoom)*(1-on/150)':y='ih/2-(ih/zoom/2)'",                                 # paneo der -> izq
    "z='min(1+0.0019*on,1.3)':x='iw/2-(iw/zoom/2)':y='(ih-ih/zoom)*0.18'",                       # zoom in hacia arriba (cara)
    "z='min(1+0.0015*on,1.25)':x='(iw-iw/zoom)*0.8':y='ih/2-(ih/zoom/2)'",                       # zoom in a la derecha
]


def _context(prompt):
    """Texto de LOCATION + SCENE del prompt (para elegir particulas: lluvia, brasas, polvo)."""
    m = re.findall(r"(?:SCENE|LOCATION): (.*?)\. (?=[A-Z]{4,}:|AVOID)", prompt or "")
    return " ".join(m) if m else (prompt or "")[:300]


def _clip_from_image(png, out_mp4, secs=5, idx=0, beat="tense", context=""):
    if cfg().get("animate", True):
        try:
            import animate
            return animate.render_clip(png, out_mp4, secs=secs, beat=beat, idx=idx, context=context)
        except Exception as ex:
            print("[animate] fallo, uso zoom simple:", str(ex)[:160], flush=True)
    mo = _MOTIONS[idx % len(_MOTIONS)]
    vf = ("scale=1620:2880:force_original_aspect_ratio=increase,crop=1620:2880,"
          f"zoompan={mo}:d=1:s=1080x1920:fps=30,format=yuv420p")
    video._run(["ffmpeg", "-y", "-loop", "1", "-framerate", "30", "-t", str(secs), "-i", str(Path(png).resolve()),
                "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", "30", "-an", str(Path(out_mp4).resolve())],
               Path(png).parent)


def ensure_clips(n, allow_svg=True):
    e = ep_load(n)
    if not e:
        return
    d = ep_dir(n)
    clips_dir = d / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)
    need = len(e["narration"])
    prompts_ = e.get("clips", [])
    shorts = e.get("clips_short", [])
    beats = e.get("beats", [])
    have = len(video.find_clips(n))
    made = 0
    if e.get("series") == "promo":                         # sexto video diario: promocion de bots (motor propio)
        import promo
        return promo.render_clips(n, e, d, clips_dir, have)
    if e.get("renderer") == "cutout":                      # titeres 2D procedurales: sin IA, sin GPU
        import cutout, plates, time as _t
        locs = [(s_ or {}).get("location") for s_ in (e.get("scenes") or [])]
        try:                                   # genera (gratis, SD local) hasta 4 placas que falten; el resto usa fondo procedural
            plates.ensure(locs, max_new=4, deadline=_t.time() + 420)
            plates_unload = __import__("localimg").unload
            plates_unload()
        except Exception as ex:
            print("placas omitidas:", str(ex)[:120], flush=True)
        for i in range(have, need):
            mp4 = clips_dir / f"clip{i + 1}.mp4"
            words = len(e["narration"][i].split())
            secs = round(max(float(cfg().get("min_clip_secs", 2.8)), 0.9 + words / 2.6) + ((0.8 if cfg().get("loop_ending", True) else 3.6) if i == need - 1 else 0), 1)
            amp = None
            try:     # voz de la linea (narrador o personaje) con cache: da la duracion real y la envolvente para mover la boca
                beat_i = (e.get("beats") or [])[i] if i < len(e.get("beats") or []) else "action"
                vo, ra, pi, is_ch = video.line_voice(e, i, cfg(), beat_i)
                mp3 = d / f"a{i + 1}.mp3"
                video.tts_cached(e["narration"][i], vo, ra, pi, mp3)
                secs = round(max(secs, video._dur(mp3) + 0.5 + (0.8 if i == need - 1 else 0)), 1)
                amp = video.amp_env(mp3) if is_ch else None
            except Exception as ex:
                print("voz de escena omitida:", str(ex)[:120], flush=True)
            cutout.render_clip(e, i, mp4, secs, amp=amp)
            made += 1
            print(f"clip {i + 1}/{need} listo (cutout, {(e.get('beats') or ['?'] * need)[i]})", flush=True)
        return made
    for i in range(have, min(need, len(prompts_))):
        png = d / f"img{i + 1}.png"
        mp4 = clips_dir / f"clip{i + 1}.mp4"
        how = _art(prompts_[i], png, allow_svg=allow_svg, short=shorts[i] if i < len(shorts) else None,
                   seed=(e.get("seed") or n * 100) + i,
                   props=(e.get("props") or [[]] * need)[i] if i < len(e.get("props") or []) else [],
                   action=(e.get("actions") or [""] * need)[i] if i < len(e.get("actions") or []) else "",
                   neg=e.get("neg_short"))
        beat = beats[i] if i < len(beats) else "tense"
        words = len(e["narration"][i].split())
        secs = round(max(float(cfg().get("min_clip_secs", 2.8)), 0.9 + words / 2.6) + ((0.8 if cfg().get("loop_ending", True) else 3.6) if i == need - 1 else 0), 1)  # cubre la linea hablada (+CTA en la ultima)
        _clip_from_image(png, mp4, secs=secs, idx=i, beat=beat, context=_context(prompts_[i]))
        png.unlink(missing_ok=True)
        made += 1
        print(f"clip {i + 1}/{need} listo ({how}, {beat})", flush=True)
    return made
